import threading
import unittest
from unittest.mock import Mock

import duckdb

from backend.tweet_intelligence.db_owner import _LockedResult


class QueryFailureCleanup(unittest.TestCase):
    def test_failed_query_releases_only_its_cursor_before_recovery(self):
        cursor = Mock()
        failure = duckdb.OutOfMemoryException('query allocation failed')
        cursor.execute.side_effect = failure
        connection = Mock()
        connection.cursor.return_value = cursor
        with self.assertRaises(duckdb.OutOfMemoryException) as raised:
            _LockedResult(connection, threading.RLock(), 'SELECT source', ['key'])
        self.assertIs(raised.exception, failure)
        cursor.close.assert_called_once_with()
        connection.close.assert_not_called()
