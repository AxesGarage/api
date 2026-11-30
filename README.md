# Axe's Garage monitor

This project has two independent operations:

- A Flask/Gunicorn API serving Raspberry Pi system information at `GET /system`.
- A single-run HTU21 temperature and humidity logger, started by cron, that
  writes to the existing MySQL database.

The API does not read the attached sensor. Sensor contention is outside the
current scope. The API continues to be started manually inside `screen`; cron
continues to schedule the logger.

Python **3.9 and 3.13** are the intended runtime versions during the older Pi's
separate migration to Trixie. Each Pi gets its own generated virtual environment.
Copy the source or a package between machines, then recreate the environment;
never copy an environment from another Pi or Python installation.

## Quick start

From the project directory on the Pi, with `python3-venv` available:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install '.[api,logger]'
.venv/bin/python -m pip check
if [ ! -e .env ]; then cp .env.example .env; fi
chmod 600 .env
```

Edit `.env` with the existing database settings and the channel IDs for that Pi.
If `.env` already exists, preserve it instead of copying over it. This migration
created a private `.env` in the original working copy using its previous database
settings; that file is not distributed.

Install `'.[api]'` or `'.[logger]'` instead when only one component is needed.
Activation is optional because every command explicitly selects `.venv`.

Start the API from a `screen` session:

```sh
./boot.sh
```

Keep the existing cron schedule and point its logger entry to the absolute path
of `log.sh`. Each invocation records one temperature/humidity pair and exits.
Running `./log.sh` manually also performs real database writes.

## Documentation

- [Installation, screen, cron, configuration, diagnostics, and package transfer](docs/deployment.md)
- [The `/system` response contract](docs/api.md)
- [Migration from the original layout and retired features](docs/migration.md)

`/sensor`, `/history`, `/garage`, and login endpoints are not available. The old
history service is retired; existing history data and logs are not deleted.

## Development and validation

Install both extras in a development environment, then run:

```sh
.venv/bin/python -m unittest discover -s tests -v
bash -n boot.sh log.sh
.venv/bin/python -m pip check
```

The automated tests simulate system files, the sensor, and the database. They
check the API response, retired routes, sensor retry/close behavior, external
configuration, and paired-insert commit/rollback behavior without hardware
access or database writes. Run installation and tests under both Python 3.9 and
3.13 when changing dependencies or packaging. Compatibility declarations alone
are not proof of runtime compatibility.

The root `test_sensor.py` and `test_database.py` are separate, manual diagnostics
for the actual Pi. They are not part of automated test discovery above. See the
deployment guide for their prerequisites and read-only commands.

To build transportable application packages:

```sh
python3 -m venv .venv-build
.venv-build/bin/python -m pip install build
.venv-build/bin/python -m build
```

Build output goes into ignored `dist/`. The source archive includes launch
scripts and documentation; the wheel installs the `axe` package and the
`axesgarage-log` console command. Dependencies are installed for the target
interpreter. Neither format includes private configuration or a virtual
environment. See the deployment guide before transferring or replacing a live
installation.

## Source layout

- `axe/api.py`, `axe/system.py`: the system-only API and Linux statistics.
- `axe/logger.py`: a single sensor/database logging operation.
- `axe/util.py`, `axe/htu21_bus.py`: existing formatting and sensor helpers; the
  sensor driver is imported only when a sensor read is requested.
- `main.py`, `logger.py`: compatibility entry points for existing invocations.
- `boot.sh`, `log.sh`: launchers that select `.venv` and load private settings.
- `pyproject.toml`: package metadata and separate dependency extras.

Generated environments, credentials, logs, local migration backups, and history
are excluded from Git and application packages. The obsolete checked-in
environment files are removed after being backed up locally. Review and manage
staging through the usual PhpStorm workflow. `.idea/` and `.vscode/` are local
only: their files are preserved, ignored, and no longer tracked by Git.
