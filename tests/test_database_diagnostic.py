"""Exercise the manual diagnostic without a live database."""

import unittest
from unittest.mock import Mock, call, patch

import test_database


class DatabaseDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.connection = Mock()
        self.cursor = self.connection.cursor.return_value
        self.cursor.fetchall.return_value = [("GRANT INSERT ON sensorLogger.measurement_reading",)]
        connector = patch("test_database.createConnection", return_value=self.connection)
        connector.start()
        self.addCleanup(connector.stop)
        output = patch("builtins.print")
        self.output = output.start()
        self.addCleanup(output.stop)

    def test_default_checks_grants_without_selecting_or_writing(self):
        test_database.main([])
        self.cursor.execute.assert_called_once_with("SHOW GRANTS")
        self.cursor.fetchone.assert_not_called()
        self.connection.commit.assert_not_called()
        self.cursor.close.assert_called_once_with()
        self.connection.close.assert_called_once_with()

    def test_read_row_requires_explicit_option(self):
        self.cursor.fetchone.return_value = (123,)
        test_database.main(["--read-row"])
        self.assertEqual(
            self.cursor.execute.call_args_list,
            [call("SHOW GRANTS"), call(test_database.READ_TEST_QUERY)],
        )
        self.output.assert_any_call((123,))
        self.connection.commit.assert_not_called()
        self.cursor.close.assert_called_once_with()
        self.connection.close.assert_called_once_with()

    def test_query_failure_closes_cursor_and_connection(self):
        self.cursor.execute.side_effect = RuntimeError("permission denied")
        with self.assertRaisesRegex(RuntimeError, "permission denied"):
            test_database.main([])
        self.cursor.close.assert_called_once_with()
        self.connection.close.assert_called_once_with()

    def test_cursor_creation_failure_closes_connection(self):
        self.connection.cursor.side_effect = RuntimeError("cursor unavailable")
        with self.assertRaisesRegex(RuntimeError, "cursor unavailable"):
            test_database.main([])
        self.connection.close.assert_called_once_with()

    def test_cursor_close_failure_still_closes_connection(self):
        self.cursor.close.side_effect = RuntimeError("close failed")
        with self.assertRaisesRegex(RuntimeError, "close failed"):
            test_database.main([])
        self.connection.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
