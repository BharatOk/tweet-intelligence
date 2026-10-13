import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from fastapi.testclient import TestClient
from backend.tweet_intelligence import config, search
from backend.tweet_intelligence.db_owner import DatabaseOwner


class SettingsPreservation(unittest.TestCase):
    def test_read_lock_never_resets_or_overwrites_for_any_operation(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'settings.json'
            manager = config.ConfigManager(path)
            manager.update_settings({'x':{'expected_account':'@custom','last_automatic_date':'2026-10-13'}})
            before = path.read_bytes()
            for operation in (manager.load_settings, lambda:manager.update_settings({'schedule':{'x_time':'12:30'}}), lambda:manager.record_automatic_attempt('x','2026-10-14')):
                with self.subTest(operation=operation), patch.object(manager,'_read_existing',side_effect=PermissionError('locked')):
                    with self.assertRaises(PermissionError):operation()
                self.assertEqual(path.read_bytes(),before)

    def test_corrupt_non_object_is_preserved_and_automatic_runs_disabled(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'settings.json';path.write_bytes(b'[1,2,3]')
            settings=config.ConfigManager(path).load_settings()
            self.assertFalse(settings['schedule']['automatic_enabled'])
            self.assertEqual(next(path.parent.glob('*.corrupt-*')).read_bytes(),b'[1,2,3]')
            self.assertIsInstance(json.loads(path.read_text()),dict)

    def test_failed_quarantine_keeps_only_original(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'settings.json';path.write_bytes(b'broken original')
            with patch.object(config.shutil,'copy2',side_effect=OSError('disk full')):
                with self.assertRaises(OSError):config.ConfigManager(path).load_settings()
            self.assertEqual(path.read_bytes(),b'broken original')


class LocalBoundary(unittest.TestCase):
    def test_every_transport_rejects_foreign_and_malformed_origins(self):
        with patch.object(search,'get_default_engine',return_value=Mock(degraded=True)):
            from backend.tweet_intelligence.core import create_app
            app=create_app(db_owner=DatabaseOwner(':memory:'))
        try:
            client=TestClient(app)
            for path in ('/health','/v1/settings','/sse','/messages/'):
                for origin in ('https://evil.example','null','http://[invalid','chrome-extension://unknown','http://127.0.0.1:9999'):
                    with self.subTest(path=path,origin=origin):
                        self.assertEqual(client.get(path,headers={'origin':origin}).status_code,403)
            self.assertEqual(client.get('/health',headers={'host':'evil.example'}).status_code,403)
            for origin in (None,'chrome-extension://abcckjflghfoiodbijgppbkfbojalidk','http://testserver'):
                headers={'origin':origin} if origin else {}
                self.assertEqual(client.get('/health',headers=headers).status_code,200)
        finally:app.state.db.close()

    def test_blocking_handlers_are_dispatched_as_synchronous_routes(self):
        with patch.object(search,'get_default_engine',return_value=Mock(degraded=True)):
            from backend.tweet_intelligence.core import create_app
            app=create_app(db_owner=DatabaseOwner(':memory:'))
        try:
            import inspect
            selected={'upload_content_chunk','get_x_checkpoints_endpoint','get_channel_endpoint','soft_remove_channel_endpoint'}
            routes=[route for route in app.routes if getattr(route,'name',None) in selected]
            self.assertEqual(len(routes),4)
            self.assertTrue(all(not inspect.iscoroutinefunction(route.endpoint) for route in routes))
        finally:app.state.db.close()


class BackupAndPaths(unittest.TestCase):
    def test_backup_keeps_batched_cursor_and_full_source_alive(self):
        from backend.tweet_intelligence.maintenance import backup_if_due
        with tempfile.TemporaryDirectory() as folder:
            owner=DatabaseOwner(Path(folder)/'archive.duckdb');owner.init_schema()
            try:
                cursor=owner.execute('SELECT i FROM range(100) t(i) ORDER BY i')
                self.assertEqual(cursor.fetchmany(3),[(0,),(1,),(2,)])
                connection=owner.conn
                snapshot=backup_if_due(owner,Path(folder)/'backups')
                self.assertTrue(snapshot.is_file())
                self.assertIs(owner.conn,connection)
                self.assertEqual(cursor.fetchall(),[(i,) for i in range(3,100)])
                self.assertIsNone(backup_if_due(owner,Path(folder)/'backups'))
                self.assertEqual(len(list((Path(folder)/'backups').glob('*.duckdb'))),1)
            finally:owner.close()

    def test_defaults_are_anchored_without_opening_any_live_archive(self):
        import inspect,os
        from backend.tweet_intelligence.paths import DATA_DIR,DB_PATH
        from backend.tweet_intelligence.core import create_app
        previous=Path.cwd()
        with tempfile.TemporaryDirectory() as folder:
            try:
                os.chdir(folder)
                self.assertEqual(config.ConfigManager().config_path,DATA_DIR/'settings.json')
                self.assertEqual(inspect.signature(DatabaseOwner).parameters['db_path'].default,DB_PATH)
                for key,expected in [('staging_dir',DATA_DIR/'staging'),('backup_dir',DATA_DIR/'backups'),('errors_log_path',DATA_DIR/'errors.log')]:
                    self.assertEqual(inspect.signature(create_app).parameters[key].default,expected)
                self.assertEqual(list(Path(folder).iterdir()),[])
            finally:os.chdir(previous)


class MCPThreading(unittest.IsolatedAsyncioTestCase):
    async def test_transport_dispatch_keeps_loop_running_and_direct_call_sync(self):
        import threading
        from backend.tweet_intelligence import mcp_server
        registered=[];started=threading.Event();release=threading.Event()
        def slow():
            started.set();release.wait(2);return 'full answer'
        with patch.object(mcp_server.mcp,'tool',return_value=lambda fn:registered.append(fn)):
            direct=mcp_server._threaded_tool(slow)
        task=asyncio.create_task(registered[0]())
        for _ in range(100):
            if started.is_set():break
            await asyncio.sleep(.01)
        try:
            self.assertTrue(started.is_set());self.assertFalse(task.done())
        finally:release.set()
        self.assertEqual(await task,'full answer')
        self.assertEqual(direct(),'full answer')


class RestartContinuation(unittest.TestCase):
    def test_core_restart_retains_x_cursor_counts_and_user_pause_wins(self):
        from datetime import datetime,timezone,timedelta
        from backend.tweet_intelligence import repository,scheduler
        owner=DatabaseOwner(':memory:');owner.init_schema()
        try:
            last=(datetime.now(timezone.utc)-timedelta(hours=2)).isoformat()
            repository.create_run(owner,run_id='x',source='x',status='running',counts={'saved':178},coverage={'network_wait':{'waiting':False,'last_seen':last},'cursor':{'last_id':'101'}})
            repository.create_run(owner,run_id='manual',source='x',status='paused',coverage={'collector_pause':{'since':last}})
            scheduler.recover_interrupted_runs(owner)
            row=repository.get_run(owner,'x');self.assertEqual(row['status'],'paused');self.assertEqual(row['counts']['saved'],178);self.assertEqual(row['coverage']['cursor'],{'last_id':'101'});self.assertEqual(row['coverage']['collector_pause']['since'],last)
            scheduler.pause_run(owner,'x') # Explicit user pause overrides pending automatic recovery.
            with self.assertRaises(scheduler.RunStateError):scheduler.resume_run(owner,'x',recovery=True)
            with self.assertRaises(scheduler.RunStateError):scheduler.resume_run(owner,'manual',recovery=True)
            repository.create_run(owner,run_id='auto',source='x',status='running',coverage={'network_wait':{'waiting':False,'last_seen':last}})
            scheduler.recover_interrupted_runs(owner)
            resumed=scheduler.resume_run(owner,'auto',recovery=True)
            self.assertEqual(resumed['status'],'running');self.assertGreater(resumed['coverage']['collector_pause']['paused_ms'],7190000)
        finally:owner.close()


class SnapshotIntegrity(unittest.TestCase):
    def test_snapshot_retains_nested_source_and_catalog_stays_owner_scoped(self):
        import duckdb
        from backend.tweet_intelligence import repository,transcripts
        with tempfile.TemporaryDirectory() as folder:
            owner=DatabaseOwner(Path(folder)/'source.duckdb');owner.init_schema()
            try:
                source=transcripts.build_transcript_payload('video','en',False,[{'text':'full parent '+str(i),'start':i*2,'duration':1} for i in range(20)])
                source.update(embeddings=[[1.0]+[0.0]*383],chunk_spans=[{'text':source['text'],'start_char':0,'end_char':len(source['text'])}],model_name='all-MiniLM-L6-v2')
                repository.upsert_transcript(owner,source)
                expected=repository.get_transcript(owner,'video')
                path=owner.backup(Path(folder)/'backups')
                with duckdb.connect(str(path),read_only=True) as snapshot:
                    self.assertEqual(repository.get_transcript(snapshot,'video'),expected)
                owner.execute("ATTACH ':memory:' AS ephemeral")
                owner.execute('CREATE TABLE ephemeral.temporary_table(i INTEGER)')
                self.assertEqual(len(owner.get_table_names()),8)
                owner.execute('DETACH ephemeral')
            finally:owner.close()


class DailyBackupDispatch(unittest.TestCase):
    def test_maintenance_runs_while_youtube_scheduler_is_busy(self):
        import threading
        from backend.tweet_intelligence import scheduler
        from backend.tweet_intelligence.maintenance import backup_if_due
        with tempfile.TemporaryDirectory() as folder:
            owner=DatabaseOwner(Path(folder)/'archive.duckdb');owner.init_schema()
            manager=scheduler.SchedulerManager(owner, Mock())
            busy=threading.Event();release=threading.Event();completed=threading.Event();results=[]
            def youtube(_):
                busy.set();release.wait(3)
            def backup():
                if busy.wait(2):
                    results.append(backup_if_due(owner,Path(folder)/'backups'))
                    completed.set()
            try:
                with patch.object(manager,'trigger_scheduled_youtube_if_due',side_effect=youtube), patch('backend.tweet_intelligence.youtube_retries.dispatch_due'):
                    manager.start_background_runner(Mock(),backup_func=backup)
                    self.assertTrue(completed.wait(3))
                    self.assertFalse(release.is_set())
                    self.assertTrue(results[0].is_file())
                    release.set();manager.stop_background_runner()
            finally:
                release.set();manager.stop_background_runner();owner.close()
