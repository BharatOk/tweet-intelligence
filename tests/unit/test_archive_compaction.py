import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.tweet_intelligence.db_owner import DatabaseOwner, DatabaseLockError
from backend.tweet_intelligence import maintenance


class ArchiveCompactionTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.source = self.root/"source's archive.duckdb"
        self.destination = self.root/"copy's archive.duckdb"
        with DatabaseOwner(self.source) as db:
            db.init_schema()
            for i in range(19):
                db.execute("INSERT INTO transcripts(video_id,language,is_generated,text,cues,embeddings,chunk_spans,content_sha256,raw_cues,fetched_at,content_state) VALUES (?, 'en', false, ?, ?::JSON, ?::FLOAT[][], ?::JSON, 'source-hash', '[]'::JSON, CURRENT_TIMESTAMP, 'complete')",
                           [str(i),'Complete late Unicode source '+chr(0x263a)*1000,
                            '[{"text":"full cue","start_ms":0,"end_ms":1000}]',
                            json.dumps([[1.0]+[0.0]*383]),'[{"start":0,"end":10}]']).close()
        self.original_hash = hashlib.sha256(self.source.read_bytes()).hexdigest()

    def tearDown(self):
        self.folder.cleanup()

    def assert_source_untouched(self):
        self.assertEqual(hashlib.sha256(self.source.read_bytes()).hexdigest(),self.original_hash)

    def test_full_copy_preserves_nested_sources_and_composite_constraints(self):
        receipt = maintenance.create_compacted_copy(self.source,self.destination)
        self.assertEqual(receipt['tables']['transcripts']['rows'],19)
        self.assert_source_untouched()
        with DatabaseOwner(self.destination) as db:
            # Copied composite key must still reject an exact duplicate track.
            with self.assertRaises(Exception):
                db.execute("INSERT INTO transcripts SELECT * FROM transcripts WHERE video_id='0'")
            db.execute("INSERT INTO transcripts SELECT * REPLACE ('es' AS language) FROM transcripts WHERE video_id='0'").close()

    def test_verification_failure_removes_candidate_and_preserves_source(self):
        with patch.object(maintenance,'_archive_fingerprint',side_effect=[{'source':'complete'},{'source':'changed'}]):
            with self.assertRaises(maintenance.BackupVerificationError):
                maintenance.create_compacted_copy(self.source,self.destination)
        self.assertFalse(self.destination.exists())
        self.assert_source_untouched()

    def test_existing_destination_is_never_overwritten(self):
        self.destination.write_bytes(b'preserve unrelated destination')
        with self.assertRaises(maintenance.MaintenanceError):
            maintenance.create_compacted_copy(self.source,self.destination)
        self.assertEqual(self.destination.read_bytes(),b'preserve unrelated destination')
        self.assert_source_untouched()

    def test_insufficient_disk_space_prevents_candidate_creation(self):
        with patch.object(maintenance,'check_disk_space',side_effect=maintenance.InsufficientDiskSpaceError('full')):
            with self.assertRaises(maintenance.InsufficientDiskSpaceError):
                maintenance.create_compacted_copy(self.source,self.destination)
        self.assertFalse(self.destination.exists())
        self.assert_source_untouched()

    def test_offline_install_retains_verified_recovery_source(self):
        before = maintenance._archive_fingerprint(self.source)
        proof = maintenance.compact_offline_archive(self.source,self.root/'backups')
        self.assertTrue(proof['installed'])
        self.assertEqual(maintenance._archive_fingerprint(self.source),before)
        self.assertEqual(maintenance._archive_fingerprint(Path(proof['recovery_backup'])),before)
        self.assertFalse(list(self.root.glob('.tmp_compact_*')))

    def test_offline_failed_copy_keeps_original_and_recovery_backup(self):
        before = maintenance._archive_fingerprint(self.source)
        with patch.object(maintenance,'create_compacted_copy',side_effect=maintenance.BackupVerificationError('changed copy')):
            with self.assertRaises(maintenance.BackupVerificationError):
                maintenance.compact_offline_archive(self.source,self.root/'backups')
        self.assertEqual(maintenance._archive_fingerprint(self.source),before)
        backups=list((self.root/'backups').glob('*.duckdb'))
        self.assertEqual(len(backups),1)
        self.assertEqual(maintenance._archive_fingerprint(backups[0]),before)
        self.assertFalse(list(self.root.glob('.tmp_compact_*')))

    def test_atomic_replace_failure_keeps_original_and_backup(self):
        before = maintenance._archive_fingerprint(self.source)
        replace = maintenance.os.replace
        def fail_candidate(source,destination):
            if Path(source).name.startswith('.tmp_compact_'):
                raise PermissionError('Replacement unavailable')
            return replace(source,destination)
        with patch.object(maintenance.os,'replace',side_effect=fail_candidate):
            with self.assertRaises(PermissionError):
                maintenance.compact_offline_archive(self.source,self.root/'backups')
        self.assertEqual(maintenance._archive_fingerprint(self.source),before)
        self.assertEqual(len(list((self.root/'backups').glob('*.duckdb'))),1)
        self.assertFalse(list(self.root.glob('.tmp_compact_*')))

    def test_source_write_after_snapshot_prevents_replacement(self):
        compact = maintenance.create_compacted_copy
        def mutate_original(*args, **kwargs):
            proof = compact(*args, **kwargs)
            with DatabaseOwner(self.source) as owner:
                owner.execute("INSERT INTO authors(author_id,platform,name) VALUES ('late','x','Retain late write')")
            return proof
        with patch.object(maintenance,'create_compacted_copy',side_effect=mutate_original):
            with self.assertRaisesRegex(maintenance.MaintenanceError,'changed after snapshot'):
                maintenance.compact_offline_archive(self.source,self.root/'backups')
        with DatabaseOwner(self.source) as owner:
            self.assertEqual(owner.execute("SELECT name FROM authors WHERE author_id='late'").fetchone()[0],
                             'Retain late write')
        backups = list((self.root/'backups').glob('*.duckdb'))
        self.assertEqual(len(backups),1)
        self.assertFalse(list(self.root.glob('.tmp_compact_*')))

    def test_active_owner_is_refused_before_copy(self):
        with DatabaseOwner(self.source):
            with self.assertRaises(DatabaseLockError):
                maintenance.compact_offline_archive(self.source,self.root/'backups')
        self.assert_source_untouched()
        self.assertFalse((self.root/'backups').exists())


if __name__ == '__main__':
    unittest.main()
