"""Logger configuration and transaction tests; no live database or sensor."""

import os
import unittest
from unittest.mock import Mock, call, patch

from mysql.connector import Error

from axe import logger


class LoggerTests(unittest.TestCase):
    def setUp(self):
        self.environment = patch.dict(os.environ, {}, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def test_connection_uses_external_settings(self):
        settings = {
            "LOGGER_DB_HOST": "database.example",
            "LOGGER_DB_USER": "logger",
            "LOGGER_DB_PASSWORD": "test-only-password",
            "LOGGER_DB_NAME": "sensorLogger",
            "LOGGER_DB_PORT": "3307",
        }
        with patch.dict(os.environ, settings), patch("axe.logger.mysql.connector.connect") as connect:
            self.assertIs(logger.createConnection(), connect.return_value)
        connect.assert_called_once_with(
            host="database.example", user="logger", password="test-only-password",
            database="sensorLogger", port=3307,
        )

    def test_missing_configuration_fails_before_connecting(self):
        with patch("axe.logger.mysql.connector.connect") as connect:
            with self.assertRaisesRegex(ValueError, "LOGGER_DB_HOST"):
                logger.createConnection()
        connect.assert_not_called()

    def test_explicitly_empty_password_is_allowed(self):
        with patch.dict(os.environ, {"LOGGER_DB_PASSWORD": ""}):
            self.assertEqual(logger.required_setting("LOGGER_DB_PASSWORD"), "")

    def test_two_readings_commit_together(self):
        connection = Mock()
        cursor = connection.cursor.return_value
        with patch("axe.logger.createConnection", return_value=connection):
            logger.experimentLog(21.5, 48.0)
        self.assertEqual(
            cursor.execute.call_args_list,
            [call(logger.WRITE_LOG_QUERY, (1, 21.5)), call(logger.WRITE_LOG_QUERY, (2, 48.0))],
        )
        connection.commit.assert_called_once_with()
        connection.rollback.assert_not_called()
        cursor.close.assert_called_once_with()
        connection.close.assert_called_once_with()

    def test_failed_second_insert_rolls_back_both_readings(self):
        connection = Mock()
        cursor = connection.cursor.return_value
        cursor.execute.side_effect = [None, Error("insert failed")]
        with patch("axe.logger.createConnection", return_value=connection):
            with self.assertRaises(Error):
                logger.experimentLog(21.5, 48.0)
        connection.commit.assert_not_called()
        connection.rollback.assert_called_once_with()
        cursor.close.assert_called_once_with()
        connection.close.assert_called_once_with()

    def test_connection_closes_when_cursor_creation_fails(self):
        connection = Mock()
        connection.cursor.side_effect = Error("cursor failed")
        with patch("axe.logger.createConnection", return_value=connection):
            with self.assertRaises(Error):
                logger.experimentLog(21.5, 48.0)
        connection.rollback.assert_called_once_with()
        connection.close.assert_called_once_with()

    def test_channel_ids_are_configurable_per_pi(self):
        connection = Mock()
        with patch.dict(os.environ, {"LOGGER_TEMPERATURE_CHANNEL_ID": "11", "LOGGER_HUMIDITY_CHANNEL_ID": "12"}), patch(
            "axe.logger.createConnection", return_value=connection
        ):
            logger.experimentLog(21.5, 48.0)
        self.assertEqual(
            connection.cursor.return_value.execute.call_args_list,
            [call(logger.WRITE_LOG_QUERY, (11, 21.5)), call(logger.WRITE_LOG_QUERY, (12, 48.0))],
        )

    def test_each_invocation_reads_once_and_clamps_humidity(self):
        for humidity, expected in ((-5, 0), (48, 48), (105, 100)):
            with self.subTest(humidity=humidity), patch(
                "axe.logger.Htu21.read", return_value={"temp_c": 21.5, "humidity_relative": humidity}
            ) as read, patch("axe.logger.experimentLog") as write:
                logger.main()
                read.assert_called_once_with()
                write.assert_called_once_with(21.5, expected)


if __name__ == "__main__":
    unittest.main()
