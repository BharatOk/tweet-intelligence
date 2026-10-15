"""Abrupt owner death must not persist part of a root/descendant delivery.

Runs only against a temporary archive. This is process-crash evidence for the
production ingestion path, not a live extension/reboot acceptance claim.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository, search
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner

RUN_ID = 'crash-delivery'


def records():
    vector = [[1.0] + [0.0] * 383]
    return [
        {'kind': 'tweet', 'tweet_id': 'root', 'author_handle': '@crash_author',
         'raw_text': 'Complete root भारत 🚀', 'content_state': 'complete', 'embeddings': vector},
        {'kind': 'tweet', 'tweet_id': 'member', 'author_handle': '@crash_author',
         'raw_text': 'Complete continuation', 'content_state': 'complete', 'embeddings': vector},
        {'kind': 'article', 'article_id': 'article', 'author_handle': '@crash_author',
         'text': 'Full article paragraph. ' * 100, 'content_state': 'complete', 'embeddings': vector},
        {'kind': 'thread', 'thread_id': 'root', 'root_tweet_id': 'root',
         'tweet_ids': ['root', 'member'], 'coverage_state': 'complete'},
    ]


def app_for(owner, root):
    from backend.tweet_intelligence.core import create_app
    return create_app(db_owner=owner, config_manager=ConfigManager(root / 'settings.json'),
                      staging_dir=root / 'staging', errors_log_path=root / 'errors.log',
                      backup_dir=root / 'backups')


def crash_during_delivery(root):
    owner = DatabaseOwner(root / 'archive.duckdb')
    owner.init_schema()
    original = repository.upsert_thread

    def write_then_die(db, record):
        original(db, record)
        # Root, member, article, author and thread SQL have executed, but the
        # atomic receipt/counters/COMMIT have not. No exception rollback runs.
        os._exit(73)

    with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
        with TestClient(app_for(owner, root)) as client:
            with patch.object(repository, 'upsert_thread', side_effect=write_then_die):
                client.post('/v1/x/batches', json={'run_id': RUN_ID, 'records': records()})
    raise AssertionError('Crash boundary was not reached')


class TestXBatchProcessCrash(unittest.TestCase):
    def test_abrupt_death_rolls_back_whole_delivery_and_retry_commits_once(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            owner = DatabaseOwner(root / 'archive.duckdb')
            owner.init_schema()
            repository.create_run(owner, run_id=RUN_ID, source='x', trigger='manual')
            owner.close()
            result = subprocess.run(
                [sys.executable, '-m', 'tests.unit.test_x_batch_crash', '--crash', str(root)],
                cwd=Path(__file__).resolve().parents[2], capture_output=True, timeout=60,
            )
            self.assertEqual(result.returncode, 73, result.stderr.decode(errors='replace'))
            # Open only after the previous owner is confirmed dead.
            owner = DatabaseOwner(root / 'archive.duckdb')
            owner.init_schema()
            try:
                self.assertIsNone(repository.get_tweet(owner, 'root'))
                self.assertIsNone(repository.get_tweet(owner, 'member'))
                self.assertIsNone(repository.get_article(owner, 'article'))
                self.assertIsNone(repository.get_thread(owner, 'root'))
                self.assertIsNone(repository.get_author(owner, 'author_crash_author'))
                row = repository.get_run(owner, RUN_ID)
                self.assertEqual(row['counts'], {})
                self.assertFalse((row.get('coverage') or {}).get('x_batch_receipts'))
                with patch.object(search, 'get_default_engine', return_value=Mock(degraded=False)):
                    with TestClient(app_for(owner, root)) as client:
                        payload = {'run_id': RUN_ID, 'records': records()}
                        first = client.post('/v1/x/batches', json=payload).json()
                        self.assertTrue(first['ok'], first)
                        self.assertEqual(first['data']['accepted'], 4)
                        self.assertEqual(first['data']['saved'], 4)
                        before = repository.get_run(owner, RUN_ID)
                        replay = client.post('/v1/x/batches', json=payload).json()
                        self.assertTrue(replay['data']['replayed'])
                        after = repository.get_run(owner, RUN_ID)
                        self.assertEqual(after['counts'], before['counts'])
                        self.assertEqual(after['counts']['records_processed'], 4)
                        self.assertEqual(len(after['coverage']['x_batch_receipts']), 1)
                        self.assertEqual(repository.get_tweet(owner, 'root')['raw_text'], records()[0]['raw_text'])
                        self.assertEqual(repository.get_article(owner, 'article')['text'], records()[2]['text'])
                        self.assertEqual(repository.get_thread(owner, 'root')['tweet_ids'], ['root', 'member'])
            finally:
                owner.close()


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--crash':
        crash_during_delivery(Path(sys.argv[2]))
    else:
        unittest.main()
