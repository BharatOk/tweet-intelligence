import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from backend.tweet_intelligence import paths

from backend.tweet_intelligence import __main__ as cli


class InstallationPathTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/'installation'
        package=self.root/'backend/tweet_intelligence'
        package.mkdir(parents=True)
        (self.root/'config').mkdir()
        (self.root/'backend/__init__.py').touch()
        (package/'__init__.py').touch()
        source=Path(__file__).resolve().parents[2]/'backend/tweet_intelligence/paths.py'
        shutil.copyfile(source,package/'paths.py')
        self.archive=Path(self.temp.name)/"archive with user's data"
        self.archive.mkdir()
        (self.archive/'tweet_intelligence.duckdb').touch()
        self.pointer=self.root/'config/installation.json'

    def invoke(self):
        env=dict(os.environ,PYTHONPATH=str(self.root))
        return subprocess.run([sys.executable,'-c','from backend.tweet_intelligence.paths import DATA_DIR; print(DATA_DIR)'],
                              cwd=self.temp.name,env=env,capture_output=True,text=True,timeout=20)

    def test_custom_installation_pointer_selects_the_initialized_archive(self):
        self.pointer.write_text(json.dumps({'data_dir':str(self.archive)}),encoding='utf-8')
        result=self.invoke()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(Path(result.stdout.strip()),self.archive)
        self.assertFalse((self.root/'data').exists())

    def test_invalid_or_unavailable_pointer_never_falls_back(self):
        for text in ['{broken','[]','{}','{"data_dir":""}',json.dumps({'data_dir':str(self.archive/'missing')})]:
            with self.subTest(text=text):
                self.pointer.write_text(text,encoding='utf-8')
                result=self.invoke()
                self.assertNotEqual(result.returncode,0)
                self.assertFalse((self.root/'data').exists())
                self.assertEqual(self.pointer.read_text(encoding='utf-8'),text)

    def test_custom_init_settings_report_the_actual_data_directory(self):
        (self.archive/'tweet_intelligence.duckdb').unlink()
        result=cli.init_db(self.archive)
        self.assertEqual(result,0)
        settings=json.loads((self.archive/'settings.json').read_text(encoding='utf-8'))
        self.assertEqual(Path(settings['storage']['data_dir']),self.archive)

    def test_default_selection_remains_root_based_without_creating_an_archive(self):
        result=self.invoke()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(Path(result.stdout.strip()),self.root/'data')
        self.assertFalse((self.root/'data').exists())

    def test_relative_selection_is_anchored_to_installation_not_cwd(self):
        self.pointer.write_text(json.dumps({'data_dir':str(Path('..')/self.archive.name)}),encoding='utf-8')
        result=self.invoke()
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(Path(result.stdout.strip()),self.archive)

    def test_selection_write_is_atomic_and_never_modifies_sources(self):
        settings=self.archive/'settings.json'
        settings.write_text('{"preserve":"source settings"}',encoding='utf-8')
        before={p:p.read_bytes() for p in self.archive.iterdir()}
        paths.configure_data_directory(self.archive,self.root)
        original=self.pointer.read_bytes()
        second=Path(self.temp.name)/'second archive';second.mkdir()
        (second/'tweet_intelligence.duckdb').touch()
        with patch.object(paths.os,'replace',side_effect=PermissionError('controlled failure')):
            with self.assertRaises(PermissionError):
                paths.configure_data_directory(second,self.root)
        self.assertEqual(self.pointer.read_bytes(),original)
        self.assertFalse(list((self.root/'config').glob('.installation-*.tmp')))
        self.assertEqual({p:p.read_bytes() for p in self.archive.iterdir()},before)
        with self.assertRaises(ValueError):paths.configure_data_directory(second/'missing',self.root)
        self.assertEqual(self.pointer.read_bytes(),original)

    def test_app_runtime_uses_selected_archive_settings_staging_backup_and_logs(self):
        # All source is copied so default module paths cannot reach production.
        source=Path(__file__).resolve().parents[2]/'backend'
        shutil.copytree(source,self.root/'backend',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
        (self.archive/'tweet_intelligence.duckdb').unlink()
        self.assertEqual(cli.init_db(self.archive),0)
        db=cli.DatabaseOwner(self.archive/'tweet_intelligence.duckdb')
        try:
            db.execute("INSERT INTO youtube_channels(channel_id,name,rss_url) VALUES ('UC_selected_archive','Selected source','https://www.youtube.com/feeds/videos.xml?channel_id=UC_selected_archive')")
        finally:
            db.close()
        settings_file=self.archive/'settings.json'
        settings=json.loads(settings_file.read_text(encoding='utf-8'))
        settings['schedule']['automatic_enabled']=False
        settings['accounts']['expected_x_handle']='@SelectedArchive'
        settings_file.write_text(json.dumps(settings),encoding='utf-8')
        self.pointer.write_text(json.dumps({'data_dir':str(self.archive)}),encoding='utf-8')
        script = """
import json
from pathlib import Path
from backend.tweet_intelligence import search,scheduler,paths
search.get_default_engine=lambda:None
scheduler.SchedulerManager.start_background_runner=lambda *args,**kwargs:None
from backend.tweet_intelligence.core import create_app
from fastapi.testclient import TestClient
app=create_app()
with TestClient(app) as client:
    status=client.get('/v1/status').json()
    assert status['ok'],status
    channels=client.get('/v1/channels').json()
    assert any(channel['channel_id']=='UC_selected_archive' for channel in channels['data']),channels
    assert app.state.config.load_settings()['accounts']['expected_x_handle']=='@SelectedArchive'
    assert app.state.db.db_path==paths.DATA_DIR/'tweet_intelligence.duckdb'
    assert app.state.staging_dir==paths.DATA_DIR/'staging'
    assert app.state.backup_dir==paths.DATA_DIR/'backups'
    assert app.state.errors_log_path==paths.DATA_DIR/'errors.log'
    assert app.state.data_dir==paths.DATA_DIR
    assert not (paths.PROJECT_ROOT/'data').exists()
print('Selected archive runtime paths and settings verified.')
"""
        env=dict(os.environ,PYTHONPATH=str(self.root))
        result=subprocess.run([sys.executable,'-c',script],cwd=self.temp.name,env=env,capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn('runtime paths and settings verified',result.stdout)
        self.assertFalse((self.root/'data').exists())
