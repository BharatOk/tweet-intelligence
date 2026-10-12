import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from backend.tweet_intelligence import minilm


class MiniLMCache(unittest.TestCase):
    def test_cached_snapshot_honors_custom_root_without_download_imports(self):
        with tempfile.TemporaryDirectory() as folder:
            asset = Path(folder) / ('models--' + minilm.MODEL_REPO.replace('/', '--')) / 'snapshots' / minilm.MODEL_REVISION / 'tokenizer.json'
            asset.parent.mkdir(parents=True)
            asset.write_text('{}', encoding='utf-8')
            env = {**os.environ, 'HF_HUB_CACHE': folder}
            script = "import json,sys; from backend.tweet_intelligence.minilm import model_file; print(json.dumps({'path':model_file('tokenizer.json'),'download_imported':'huggingface_hub.file_download' in sys.modules}))"
            result = subprocess.run([sys.executable, '-c', script], env=env,
                                    capture_output=True, text=True, timeout=30,
                                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            self.assertEqual(result.returncode, 0, result.stderr)
            actual = json.loads(result.stdout)
            self.assertEqual(Path(actual['path']), asset)
            self.assertFalse(actual['download_imported'])

    def test_missing_pinned_revision_uses_local_download_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            wrong = Path(folder) / ('models--' + minilm.MODEL_REPO.replace('/', '--')) / 'snapshots' / 'other-revision' / 'tokenizer.json'
            wrong.parent.mkdir(parents=True)
            wrong.write_text('{}', encoding='utf-8')
            with patch('backend.tweet_intelligence.minilm.HF_HUB_CACHE', folder), patch('huggingface_hub.hf_hub_download', return_value='fallback') as download:
                self.assertEqual(minilm.model_file('tokenizer.json'), 'fallback')
                download.assert_called_once_with(minilm.MODEL_REPO, 'tokenizer.json', revision=minilm.MODEL_REVISION, local_files_only=True)

    def test_cache_miss_retains_original_download_behavior(self):
        from huggingface_hub.errors import LocalEntryNotFoundError
        with tempfile.TemporaryDirectory() as folder:
            with patch('backend.tweet_intelligence.minilm.HF_HUB_CACHE', folder), patch('huggingface_hub.hf_hub_download', side_effect=[LocalEntryNotFoundError('missing'), 'downloaded']) as download:
                self.assertEqual(minilm.model_file('onnx/model.onnx'), 'downloaded')
                self.assertEqual(download.call_count, 2)
                self.assertEqual(download.call_args_list[0].kwargs, {'revision': minilm.MODEL_REVISION, 'local_files_only': True})
                self.assertEqual(download.call_args_list[1].kwargs, {'revision': minilm.MODEL_REVISION})
