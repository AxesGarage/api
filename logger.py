"""Compatibility entry point for existing logger invocations."""

from axe.logger import createConnection, experimentLog, main

__all__ = ["createConnection", "experimentLog", "main"]


if __name__ == "__main__":
    main()
