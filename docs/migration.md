# Migration from the original environment layout

The original repository mixed source code with a virtual environment:
`bin/`, `lib/`, `include/`, and `pyvenv.cfg` lived at the repository root. Some
launchers contained absolute paths to an older `/home/pi/services/api`
installation. The root `.gitignore` had also become the venv-generated `*`,
which hid new application files, including the logger and its sensor adapter.

The new layout separates source from the generated `.venv/`. Python package
metadata and dependency constraints live in `pyproject.toml`. The `api` and
`logger` extras can be installed independently or together. Root `main.py` and
`logger.py` are compatibility entry points; implementation lives in `axe/`.

## Preserved behavior

- The API exposes `/system` with CPU temperature, uptime, and partition usage.
- The API remains a foreground Gunicorn process started manually in `screen`.
- The logger remains a single run triggered by the existing cron schedule.
- Sensor reads use the existing HTU21 driver, explicit I2C bus 1, and up to five
  read attempts. No contention fix or new lock has been introduced.
- Temperature and clamped relative humidity are inserted into the existing
  `measurement_reading` table using the existing transaction behavior. Channel
  IDs default to 1 and 2 and can be configured separately on each Pi.
- Existing logs, sensor history data, and older migration backups are retained.

## Retired code and settings

The disabled sensor, history, relay control, and login API handlers have been
removed, along with the unused `history.py` background service. The API does not
start any other process. The former `API_ACCESS_TOKEN`, `API_ADMIN_USER`,
`API_ADMIN_PASS`, `API_HISTORY_MAX`, and `API_HISTORY_DURATION` variables are no
longer consumed.

The `uptime` dependency is replaced by Linux kernel statistics. Flask-RESTful
and relay dependencies are removed from the API. The `/system` field names are
preserved, including `partitions`, `usage`, and `uptime.minutes`, which were
incorrect or incomplete in the original README.

Database settings previously embedded in `logger.py` now belong in a private
`.env` or exported environment variables. The database schema is unchanged.
On this working copy, the previous settings were copied into `.env` with mode
0600. Other deployments must create their own configuration; `.env` is excluded
from source control and package artifacts.

## Local backup and source-control review

Before the migration, the affected original sources and checked-in environment
files were copied into a timestamped directory under `.local-backups/`. This
backup is private, ignored by Git, and may contain the old embedded database
password. Keep it local. Its parent directory is not a deployment artifact.

The obsolete checked-in `bin/` launchers, interpreter files, and `pyvenv.cfg`
are removed from the source tree after that backup. Other ignored remnants of
the former environment can remain locally; new commands use `.venv/` only.
Source control now shows those tracked files as deletions and the previously
hidden application files as new files. Review these changes in PhpStorm and
include the required new sources, metadata, configuration example, and docs.
IDE settings in `.idea/` and `.vscode/` are ignored and removed from Git's index
while their local files are preserved. This is the only index change requested
as part of the migration; all other changes remain available for the usual
PhpStorm staging workflow. No commits, pushes, or pull requests are created.

Do not restore the old `.gitignore` containing `*`, and do not add a generated
virtual environment to Git. Do not transfer the private backups, `.env`, logs,
or old sensor history as part of the application package.

## Deployment sequence

1. Keep the currently running installation and cron configuration available
   while preparing the replacement in a separate directory.
2. Follow [installation and configuration](deployment.md) with the Python
   version already installed on that Pi.
3. Run the read-only diagnostics and check the new API configuration.
4. Stop the old API before starting the replacement on the same port. Change
   the existing cron entry to the new absolute path, preserving its schedule;
   do not run both loggers concurrently.
5. Check the replacement's operation before removing the previous installation.

The OS upgrade for the older Pi is a separate project. After that upgrade,
recreate `.venv/` using Python 3.13 rather than copying or reusing the Python 3.9
environment.
