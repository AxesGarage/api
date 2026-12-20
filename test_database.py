#!/usr/bin/env python3
"""Check database connectivity and grants without writing readings."""

import argparse

from logger import createConnection


READ_TEST_QUERY = "SELECT * FROM measurement_reading LIMIT 1;"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--read-row", action="store_true",
        help="also read one measurement row (requires SELECT permission)",
    )
    args = parser.parse_args(argv)
    connection = createConnection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute("SHOW GRANTS")
        grants = cursor.fetchall()
        print("Database connection succeeded. Account grants:")
        for grant in grants:
            print(grant[0])
        print("No writes performed; connectivity and grants do not prove an insert will succeed.")
        if args.read_row:
            cursor.execute(READ_TEST_QUERY)
            print(cursor.fetchone())
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            connection.close()


if __name__ == "__main__":
    main()
