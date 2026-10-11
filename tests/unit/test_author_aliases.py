import unittest
from fastapi.testclient import TestClient
from backend.tweet_intelligence import repository
from backend.tweet_intelligence.core import create_app
from backend.tweet_intelligence.db_owner import DatabaseOwner
from backend.tweet_intelligence.search import resolve_author_filter


class AuthorAliases(unittest.TestCase):
    def setUp(self):
        self.db = DatabaseOwner(':memory:'); self.db.init_schema()
        self.original = repository.upsert_author(self.db, {'author_id': 'x:alias-test', 'platform': 'x', 'handle': 'alias_owner', 'name': 'Alias Owner'})
        self.client = TestClient(create_app(db_owner=self.db))

    def tearDown(self):
        self.client.close(); self.db.close()

    def test_save_remove_aliases_without_mutating_source_identity(self):
        path = '/v1/authors/x:alias-test/aliases'
        response = self.client.patch(path, json={'aliases': [' Nick ', 'Nick', '中文昵称']})
        self.assertEqual(response.status_code, 200)
        author = response.json()['data']
        self.assertEqual(author['aliases'], ['Nick', '中文昵称'])
        for field in ('author_id', 'platform', 'handle', 'name', 'first_seen_at', 'last_seen_at'):
            expected = self.original[field]
            if hasattr(expected, 'isoformat'): expected = expected.isoformat()
            self.assertEqual(author[field], expected)
        self.assertEqual(resolve_author_filter(self.db, '@nick')['author_id'], 'x:alias-test')
        self.assertEqual(self.client.get('/v1/authors/x:alias-test').json()['data']['aliases'], author['aliases'])
        self.assertEqual(self.client.patch(path, json={'aliases': []}).json()['data']['aliases'], [])
        self.assertIsNone(resolve_author_filter(self.db, 'nick')['author_id'])

    def test_invalid_alias_payload_never_changes_existing_aliases(self):
        repository.update_author_aliases(self.db, 'x:alias-test', ['Keep'])
        for body in ({}, {'aliases': 'wrong'}, {'aliases': ['']}, {'aliases': [42]},
                     {'aliases': ['a' * 256]}, {'aliases': ['a'] * 51}, {'aliases': [], 'unknown': True}):
            with self.subTest(body=body):
                response = self.client.patch('/v1/authors/x:alias-test/aliases', json=body)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(repository.get_author(self.db, 'x:alias-test')['aliases'], ['Keep'])
        self.assertEqual(self.client.patch('/v1/authors/x:alias-test/aliases', content='bad').status_code, 400)

    def test_missing_author_is_explicit_failure(self):
        self.assertEqual(self.client.get('/v1/authors/missing').status_code, 404)
        self.assertEqual(self.client.patch('/v1/authors/missing/aliases', json={'aliases': ['New']}).status_code, 404)
