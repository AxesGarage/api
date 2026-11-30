# Installation, operation, and transfer

## Supported environment

The deployment target is Raspberry Pi OS with Python 3.9 or 3.13. Python 3.9 is
supported during the separate migration of the older Pi to Trixie. Python 3.13
is the target after that migration. The Pi OS upgrade is outside this project.

The API needs Linux system statistics and
`/sys/class/thermal/thermal_zone0/temp`. It does not need an HTU21, I2C access,
or database access. The logger needs the existing HTU21 sensor on I2C bus 1,
permission to use `/dev/i2c-1`, and access to the existing MySQL database.

## Install from source

Copy or clone the source to the desired location on each Pi. The examples use
`/home/pi/services/api`; substitute the actual user and directory throughout,
including the cron entry. Keep the existing installation until the replacement
has been checked. If necessary, install the OS package `python3-venv` first.

From the new project directory:

```sh
cd /home/pi/services/api
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install '.[api,logger]'
.venv/bin/python -m pip check
```

For API-only installations, use `'.[api]'`. For logger-only installations, use
`'.[logger]'`. `requirements.txt` and `requirements-logger.txt` are compatibility
entry points for those two extras; run `pip install -r ...` from the repository
root. Dependency versions and Python-version conditions live in `pyproject.toml`.

The API uses Flask directly. Flask-RESTful, the relay driver, the old uptime
library, and the unrelated packages from the old environment export are no
longer required. Python 3.9 selects Gunicorn 23.0.0 and MySQL Connector 9.4.0;
Python 3.10 and newer select Gunicorn 27.0.1 and MySQL Connector 9.7.0. The two
intended runtime versions, 3.9 and 3.13, must both pass validation when changing
these constraints. The current sensor driver remains `htu21df` 0.1.4 with its
existing `wrapt` 1.x dependency.

Activation is optional. Calling `.venv/bin/python` explicitly selects the
correct environment even in cron and `screen`. Never install the project into
the OS Python with `sudo pip`.

## Configure the logger

Create the private configuration file on each Pi:

```sh
if [ ! -e .env ]; then cp .env.example .env; fi
chmod 600 .env
```

Edit `.env` with that Pi's database host, database name, user, and password.
`LOGGER_DB_PORT` defaults to 3306. Temperature and humidity channel IDs default
to 1 and 2; set `LOGGER_TEMPERATURE_CHANNEL_ID` and
`LOGGER_HUMIDITY_CHANNEL_ID` to match the existing channels for that Pi. No
tables or channel records are created by this project.

Both launch scripts load `.env` beside the script and export its assignments.
Values in this file override existing environment values with the same names.
It is trusted shell code: use shell assignment syntax, quote spaces and special
characters, and allow only the service account to edit it. A password containing
a single quote can use shell escaping, for example `'part'\''rest'`.

To keep configuration elsewhere, export `AXESGARAGE_CONFIG` as its absolute
path before starting a script. A missing configuration file is allowed for
API-only use or when all logger settings are already exported; the logger fails
if a required database variable is absent. An explicitly empty database password
is allowed. The direct Python and console entry points do not load `.env`; their
settings must already be exported.

Optional `API_BIND`, `API_LOG_DIR`, and `AXESGARAGE_VENV` settings control the
bind address, API log directory, and environment location. The defaults are
`0.0.0.0:5000`, `logs/`, and `.venv/` beside the launch scripts. Use absolute paths
for directory overrides so invocation from another directory remains reliable.

## Start the API in screen

Continue using the existing manual `screen` workflow:

```sh
screen -S axesgarage-api
/home/pi/services/api/boot.sh
```

Detach with `Ctrl-A`, then `D`. Reattach with `screen -r axesgarage-api`. Stop
the foreground server with `Ctrl-C` before starting a replacement on the same
port. The API does not start the logger or any history process.

The launch script creates the log directory when needed. Access and error logs
go to `logs/access.log` and `logs/error.log`; existing external log rotation can
continue to manage them. Extra arguments are passed to Gunicorn, for example:

```sh
/home/pi/services/api/boot.sh --check-config
curl --fail http://127.0.0.1:5000/system
```

Only `/system` is available. See [the API contract](api.md). `main:app` remains
an import-compatible entry point for older manual Gunicorn commands.

## Run the logger from cron

`log.sh` performs one sensor read and exits after committing the temperature and
humidity inserts in a single transaction. It does not loop or run a scheduler.
It can be invoked from any working directory. Keep the existing cron interval;
for example, this records once per minute:

```cron
* * * * * /home/pi/services/api/log.sh >> /home/pi/services/api/logs/logger.log 2>&1
```

Create the log directory before using that redirection, even if the API is not
installed:

```sh
mkdir -p /home/pi/services/api/logs
```

Do not add a second entry if an existing entry already starts the logger. The
sensor adapter still selects bus 1 and retains the existing retry behavior.
Sensor contention and overlap prevention are outside this update.

## Checks on the actual Pi

With the appropriate extras installed:

```sh
# Sensor read only; no database access.
.venv/bin/python test_sensor.py

# Database SELECT only; no sensor read and no database write.
set -a
. ./.env
set +a
.venv/bin/python test_database.py
```

Avoid running the sensor diagnostic during a scheduled logger read. The database
diagnostic reads one existing `measurement_reading` row. Running `log.sh`,
`logger.py`, `python -m axe.logger`, or `axesgarage-log` performs real inserts;
those are operational commands, not read-only tests.

## Transfer and upgrade

Transfer application source or a built package, with private configuration
handled separately. Do not copy `.venv/`, the old root-level environment files,
logs, backups, or `history.json`. Recreate the environment on the destination.
Interpreter paths and compiled dependencies belong to the destination machine.

For an application package, build on a development machine:

```sh
python3 -m venv .venv-build
.venv-build/bin/python -m pip install build
.venv-build/bin/python -m build
```

`dist/` contains a source archive and an application wheel. The source archive
includes the launch scripts, configuration example, documentation, and tests.
Extract it on the Pi and follow the source installation steps above. It excludes
private configuration and runtime data.

The wheel is useful when only the installed Python entry points are wanted:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install './axesgarage_monitor-0.2.0-py3-none-any.whl[api,logger]'
```

The application wheel contains Python code; dependencies are resolved and
installed on the target. It does not install `boot.sh`, `log.sh`, or `.env` into
the current directory. For wheel-only use, export the logger settings and run
`.venv/bin/axesgarage-log`; start the API with
`.venv/bin/python -m gunicorn --bind 0.0.0.0:5000 axe.api:app`.

These installation commands require access to a package index. Offline transfer
also requires dependency wheels matching the target's Python version and ARM
architecture; an application wheel alone is not an offline dependency bundle.

After changing the Pi's Python version, create a new environment with the new
interpreter and reinstall. Keep the previous installation for rollback until
the API, read-only diagnostics, and scheduled operation have been checked.
See [migration notes](migration.md) for the changes from the original layout.
