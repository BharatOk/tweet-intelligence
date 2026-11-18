import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.config import ConfigManager
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence import repository


class TranscriptProjectionTests(unittest.TestCase):
    def test_all_selectors_exclude_vectors_before_materialization(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with DatabaseOwner(root/'archive.duckdb') as db:
                db.init_schema()
                text = 'full transcript late unique source ' * 1000
                cues = [{'start_ms':0,'end_ms':1000,'text':text}]
                repository.upsert_transcript(db, {
                    'video_id':'projection','language':'en','is_generated':False,
                    'text':text,'cues':cues,'embeddings':[[1.0]+[0.0]*383],
                    'chunk_spans':[{'start':0,'end':len(text)}],
                })
                app = create_app(db_owner=db,config_manager=ConfigManager(root/'settings.json'),
                                 staging_dir=root/'staging',errors_log_path=root/'errors.log',backup_dir=root/'backups')
                with TestClient(app) as client:
                    for selector in ['', '&language=en', '&is_generated=false', '&language=en&is_generated=false']:
                        with self.subTest(selector=selector):
                            full = client.get('/v1/transcripts/projection?include_embeddings=true'+selector).json()['data']
                            with patch.object(db,'execute',wraps=db.execute) as execute:
                                response = client.get('/v1/transcripts/projection?include_embeddings=false'+selector)
                            self.assertEqual(response.status_code,200)
                            light = response.json()['data']
                            project = lambda row: {k:v for k,v in row.items() if k not in ('embeddings','chunk_spans')}
                            expected = [project(r) for r in full] if isinstance(full,list) else project(full)
                            self.assertEqual(light,expected)
                            row = light[0] if isinstance(light,list) else light
                            self.assertEqual(row['text'],text)
                            self.assertEqual(row['cues'],cues)
                            # Only whole-row reads matter: any `SELECT *` from transcripts
                            # must carry the EXCLUDE. Column-narrow reads (llm_queue's
                            # text/cues backfill) never touch the vectors.
                            sql = [c.args[0] for c in execute.call_args_list
                                   if 'FROM transcripts' in c.args[0]
                                   and c.args[0].lstrip().startswith('SELECT *')]
                            self.assertEqual(len(sql), 1, sql)
                            self.assertIn('EXCLUDE (embeddings, chunk_spans)',sql[0])
                    self.assertEqual(client.get('/v1/transcripts/missing?include_embeddings=false').status_code,404)
                    self.assertTrue(repository.get_transcript(db,'projection')['embeddings'])


if __name__ == '__main__':
    unittest.main()
