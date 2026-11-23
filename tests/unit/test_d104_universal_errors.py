import asyncio
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

from backend.tweet_intelligence import repository
from backend.tweet_intelligence.db_owner import DatabaseOwner


class D104UniversalErrors(unittest.TestCase):
    def test_record_error_creates_sentinel_and_list_errors_tags_facet(self):
        db = DatabaseOwner(':memory:')
        db.init_schema()
        try:
            run_id = repository.record_error(db, {
                'source': 'scheduler', 'code': 'BACKUP_FAILED',
                'message': 'Daily backup failed', 'action': 'Check disk',
                'retryable': True,
            }, facet='scheduler')
            self.assertEqual(run_id, 'system:scheduler')

            errors = repository.list_errors(db)
            self.assertEqual(len(errors), 1)
            err = errors[0]
            self.assertEqual(err['run_id'], 'system:scheduler')
            self.assertEqual(err['facet'], 'scheduler')
            self.assertEqual(err['source'], 'system:scheduler')
            self.assertTrue(err.get('system_error'))
            self.assertEqual(err['code'], 'BACKUP_FAILED')
            self.assertFalse(err['resolved'])
            self.assertIn('first_seen_at', err)
            self.assertIn('last_seen_at', err)
        finally:
            db.close()

    def test_record_error_dedups_and_increments_occurrences(self):
        db = DatabaseOwner(':memory:')
        db.init_schema()
        try:
            payload = {
                'source': 'llm', 'code': 'LLM_TOPIC_BOXES_FAILED',
                'message': 'timeout', 'action': 'retry', 'retryable': True,
                'item_id': 'vid1', 'stage': 'topic_boxes',
            }
            repository.record_error(db, payload, facet='llm')
            repository.record_error(db, payload, facet='llm')
            errors = repository.list_errors(db)
            self.assertEqual(len(errors), 1)
            self.assertGreaterEqual(int(errors[0].get('occurrences', 1)), 2)
            self.assertEqual(errors[0]['first_seen_at'] <= errors[0]['last_seen_at'], True)
        finally:
            db.close()

    def test_resolve_matching_errors_does_not_mass_resolve_system_sentinels(self):
        db = DatabaseOwner(':memory:')
        db.init_schema()
        try:
            repository.record_error(db, {
                'source': 'scheduler', 'code': 'X_STALL_CHECK_FAILED',
                'message': 'stall check failed', 'action': 'inspect',
                'retryable': True,
            }, facet='scheduler')
            # source-only resolve must not touch system sentinel rows
            resolved = repository.resolve_matching_errors(db, source='system:scheduler')
            self.assertEqual(resolved, 0)
            errors = repository.list_errors(db)
            self.assertEqual(len(errors), 1)
            self.assertFalse(errors[0]['resolved'])
        finally:
            db.close()

    def test_core_log_error_with_no_run_id_routes_to_universal_ledger(self):
        from backend.tweet_intelligence.core import log_error
        db = DatabaseOwner(':memory:')
        db.init_schema()
        try:
            log_error(db, None, {
                'source': 'core', 'code': 'DAILY_BACKUP_FAILED',
                'message': 'disk full', 'action': 'free space',
                'retryable': True,
            })
            errors = repository.list_errors(db)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]['facet'], 'core')
            self.assertTrue(str(errors[0]['source']).startswith('system:'))
            self.assertEqual(errors[0]['code'], 'DAILY_BACKUP_FAILED')
        finally:
            db.close()

    def test_v1_errors_includes_system_errors(self):
        from fastapi.testclient import TestClient
        from backend.tweet_intelligence.core import create_app
        from backend.tweet_intelligence.config import ConfigManager
        import tempfile
        from pathlib import Path

        db = DatabaseOwner(':memory:')
        db.init_schema()
        try:
            repository.record_error(db, {
                'source': 'llm', 'code': 'LLM_TOPIC_BOXES_FAILED',
                'message': '503', 'action': 'retry', 'retryable': True,
            }, facet='llm')
            with tempfile.TemporaryDirectory() as folder:
                app = create_app(db_owner=db, config_manager=ConfigManager(Path(folder) / 'settings.json'))
                res = TestClient(app).get('/v1/errors?limit=10').json()['data']
            self.assertEqual(res['total'], 1)
            self.assertEqual(res['items'][0]['facet'], 'llm')
            self.assertTrue(res['items'][0].get('system_error'))
        finally:
            db.close()

    def test_resolve_system_errors_only_touches_named_sentinel(self):
        db = DatabaseOwner(':memory:')
        db.init_schema()
        try:
            repository.record_error(db, {'source': 'llm', 'code': 'D104_TEST_LLM', 'message': 't', 'retryable': True}, facet='llm')
            repository.record_error(db, {'source': 'scheduler', 'code': 'D104_TEST_SCHED', 'message': 't', 'retryable': True}, facet='scheduler')
            resolved = repository.resolve_system_errors(db, facet='llm', codes=['D104_TEST_LLM'])
            self.assertEqual(resolved, 1)
            errs = repository.list_errors(db)
            by_facet = {e['facet']: e for e in errs}
            self.assertTrue(by_facet['llm']['resolved'])
            self.assertFalse(by_facet['scheduler']['resolved'])
        finally:
            db.close()


    def test_mcp_tool_error_string_reaches_system_mcp_ledger_and_dedups(self):
        from backend.tweet_intelligence import mcp_server
        db = DatabaseOwner(':memory:')
        db.init_schema()
        previous = mcp_server._ACTIVE_DB
        try:
            mcp_server.set_active_db(db)
            with patch.object(mcp_server, 'search_content', side_effect=RuntimeError('search backend down')):
                first = mcp_server.search_tweets('q')
                second = mcp_server.search_tweets('q')
            # The caller's documented string contract is unchanged.
            self.assertEqual(first, 'Error executing search_tweets: search backend down')
            self.assertEqual(second, first)
            errors = repository.list_errors(db)
            self.assertEqual(len(errors), 1)
            err = errors[0]
            self.assertEqual(err['run_id'], 'system:mcp')
            self.assertEqual(err['facet'], 'mcp')
            self.assertEqual(err['source'], 'system:mcp')
            self.assertEqual(err['code'], 'MCP_TOOL_FAILED')
            self.assertFalse(err['resolved'])
            self.assertGreaterEqual(int(err.get('occurrences', 1)), 2)
            self.assertIn('search backend down', str(err.get('technical_context', '')))
        finally:
            mcp_server.set_active_db(previous)
            db.close()

    def test_async_mcp_tool_guard_records_raise_without_changing_the_exception(self):
        from backend.tweet_intelligence import mcp_server
        db = DatabaseOwner(':memory:')
        db.init_schema()
        previous = mcp_server._ACTIVE_DB
        registered = []
        try:
            mcp_server.set_active_db(db)
            with patch.object(mcp_server.mcp, 'tool', return_value=lambda fn: registered.append(fn)):
                @mcp_server.mcp_tool_with_error_ledger()
                async def boom_tool():
                    raise RuntimeError('boom in async tool')

            self.assertEqual(len(registered), 1)
            with self.assertRaisesRegex(RuntimeError, 'boom in async tool'):
                asyncio.run(registered[0]())
            errors = repository.list_errors(db)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]['facet'], 'mcp')
            self.assertEqual(errors[0]['code'], 'MCP_TOOL_FAILED')
            self.assertIn('boom_tool', errors[0]['message'])
        finally:
            mcp_server.set_active_db(previous)
            db.close()

    def test_threaded_mcp_tool_guard_records_raise_without_changing_the_exception(self):
        from backend.tweet_intelligence import mcp_server
        db = DatabaseOwner(':memory:')
        db.init_schema()
        previous = mcp_server._ACTIVE_DB
        registered = []
        try:
            mcp_server.set_active_db(db)

            def boom_tool():
                raise RuntimeError('boom in threaded tool')

            with patch.object(mcp_server.mcp, 'tool', return_value=lambda fn: registered.append(fn)):
                direct = mcp_server._threaded_tool(boom_tool)

            self.assertEqual(len(registered), 1)
            with self.assertRaisesRegex(RuntimeError, 'boom in threaded tool'):
                asyncio.run(registered[0]())
            # Direct sync callers keep the original contract (no ledger side effect).
            with self.assertRaisesRegex(RuntimeError, 'boom in threaded tool'):
                direct()
            errors = repository.list_errors(db)
            self.assertEqual(len(errors), 1)
            self.assertEqual(errors[0]['facet'], 'mcp')
            self.assertEqual(errors[0]['code'], 'MCP_TOOL_FAILED')
        finally:
            mcp_server.set_active_db(previous)
            db.close()


if __name__ == '__main__':
    unittest.main()
