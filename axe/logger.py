"""Record one HTU21/Si7021 reading, then exit for the next cron invocation."""

import os

import mysql.connector
from mysql.connector import Error

from .util import Htu21

WRITE_LOG_QUERY = (
    "INSERT INTO measurement_reading (recorded, channel_id, value) "
    "VALUES (NOW(), %s, %s);"
)


def required_setting(name):
    value = os.environ.get(name)
    if value is None or (not value and name != "LOGGER_DB_PASSWORD"):
        raise ValueError(f"Set {name} in the environment or the launcher's configuration file")
    return value


def createConnection():
    """Open the existing logger database using external configuration."""
    return mysql.connector.connect(
        host=required_setting("LOGGER_DB_HOST"),
        user=required_setting("LOGGER_DB_USER"),
        password=required_setting("LOGGER_DB_PASSWORD"),
        database=required_setting("LOGGER_DB_NAME"),
        port=int(os.environ.get("LOGGER_DB_PORT", "3306")),
    )


def experimentLog(temp, humidity):
    temperature_channel = int(os.environ.get("LOGGER_TEMPERATURE_CHANNEL_ID", "1"))
    humidity_channel = int(os.environ.get("LOGGER_HUMIDITY_CHANNEL_ID", "2"))
    connection = createConnection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(WRITE_LOG_QUERY, (temperature_channel, temp))
        cursor.execute(WRITE_LOG_QUERY, (humidity_channel, humidity))
        connection.commit()
    except Error:
        connection.rollback()
        raise
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            connection.close()


def main():
    data = Htu21.read()
    humidity = max(min(data["humidity_relative"], 100), 0)
    experimentLog(data["temp_c"], humidity)


if __name__ == "__main__":
    main()
