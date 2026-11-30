#!/usr/bin/env python3
"""Run a read-only query against the logger database."""

from logger import createConnection


READ_TEST_QUERY = "SELECT * FROM measurement_reading LIMIT 1;"


def main():
    connection = createConnection()
    cursor = connection.cursor()
    try:
        cursor.execute(READ_TEST_QUERY)
        print(cursor.fetchone())
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    main()
