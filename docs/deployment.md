# Installation, operation, and transfer

## Supported environment

Python 3.9 and 3.13 are the intended runtime versions. Both deployed Pis now
run Raspbian Trixie with Python 3.13.5; Python 3.9 remains a compatibility
target. See the [deployment record](deployments.md) for hardware evidence.
OS upgrades are outside this project.

The API needs Linux system statistics and
`/sys/class/thermal/thermal_zone0/temp`. It needs no sensor or database access.
The logger needs an HTU21 or Si7021 at address `0x40` on I2C bus 1, permission
to use `/dev/i2c-1`, and access to the existing MySQL database.

The sensor adapter accepts reset register `0x02` for HTU21-compatible devices
and `0x3A` for Si7021. These values select compatible startup behavior; they
are not a complete model-identification test. Unknown values remain errors.
Si7021 humidity conversion is allowed 50 ms, with CRC checks and read retries.

## I2C prerequisites

Enable I2C through `sudo raspi-config` (Interface Options, I2C), then reboot
if requested. Check access as the account that will run cron:

```sh
ls -l /dev/i2c-1
id
test -r /dev/i2c-1 && test -w /dev/i2c-1
```

On these Pis, the device belongs to group `i2c`. If necessary, add the service
account with `sudo usermod -aG i2c pi`, substituting the actual account, and
log in again. Installing a Python driver does not enable a missing OS bus.
Do not run sensor diagnostics during a scheduled sensor read.

## Install from source

For an existing installation, first follow
[replacement and rollback](#replacement-and-rollback). Keep the previous
installation until the replacement has been checked.

Extract the approved source artifact into the final application directory.
Examples use `/home/pi/services/api`; substitute the actual path throughout.
With the OS package `python3-venv` available:

```sh
cd /home/pi/services/api
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install '.[api,logger]'
.venv/bin/python -m pip check
```

Use `'.[api]'` or `'.[logger]'` for a single component. The compatibility
files `requirements.txt` and `requirements-logger.txt` install those extras
from the repository root. Dependency versions live in `pyproject.toml`.

Python 3.9 selects Gunicorn 23.0.0 and MySQL Connector 9.4.0; Python 3.10 and
newer select Gunicorn 27.0.1 and MySQL Connector 9.7.0. The sensor dependency
remains `htu21df` 0.1.4 with `wrapt` 1.x. Validate clean installation and
tests on both intended Python versions when changing packaging or dependencies.

Virtual-environment activation is optional. Explicitly invoking
`.venv/bin/python` selects the right environment in cron and screen.
Never use `sudo pip` to install into the OS Python. Do not copy or relocate
virtual environments; create each one at its final path on its destination.

### ARMv6 wheel metadata troubleshooting

On piBasement, pip installed piwheels files named for ARMv6 whose internal
`WHEEL` tags said ARMv7. Pip 26.3.1 reported MarkupSafe 3.0.4, wrapt 1.17.3,
and MySQL Connector 9.7.0 as unsupported, although imports succeeded.
piGarage (ARMv7) passed the normal installation checks without this remedy.

Only for that observed mismatch on Python 3.13, reinstall the same versions
from PyPI:

```sh
PIP_CONFIG_FILE=/dev/null \
PIP_INDEX_URL=https://pypi.org/simple \
PIP_EXTRA_INDEX_URL= \
WRAPT_INSTALL_EXTENSIONS=false \
.venv/bin/python -m pip install --no-cache-dir --force-reinstall --no-deps \
  --no-binary=MarkupSafe,wrapt \
  'MarkupSafe==3.0.4' 'wrapt==1.17.3' 'mysql-connector-python==9.7.0'
.venv/bin/python -m pip check
```

This procedure was verified on piBasement without Python development headers:
MarkupSafe fell back to its pure Python build, wrapt's extension was disabled,
and MySQL Connector used its portable wheel. Optional C acceleration is absent.
The environment settings apply only to this command; global pip configuration
and application dependency versions stay unchanged. Investigate other errors
rather than treating this as a general installation fix.

## Configure the logger

Create the private configuration without overwriting an existing file:

```sh
if [ ! -e .env ]; then cp .env.example .env; fi
chmod 600 .env
```

Edit it with that Pi's database host, database name, user, and password.
`LOGGER_DB_PORT` defaults to 3306. Temperature and humidity channel IDs default
to 1 and 2. Set `LOGGER_TEMPERATURE_CHANNEL_ID` and
`LOGGER_HUMIDITY_CHANNEL_ID` for the destination; see the
[device inventory](deployments.md). No tables or channel records are created.

Both launch scripts load and export shell assignments from the adjacent
`.env`. They override environment values with matching names. This is trusted
shell code: quote spaces and special characters, and allow only the service
account to edit it. For example, a password with a single quote can use
`'part'\''rest'`.

To store configuration elsewhere, export `AXESGARAGE_CONFIG` as its absolute
path before starting a script. A missing file is allowed for API-only use or
when logger settings are already exported. Missing required logger variables
cause an error; an explicitly empty database password is allowed.

Direct Python and console entry points do not load `.env`; export settings
before invoking them. Optional `API_BIND`, `API_LOG_DIR`, and
`AXESGARAGE_VENV` default to `0.0.0.0:5000`, adjacent `logs/`, and adjacent
`.venv/`. Use absolute paths for directory overrides.

## Start and stop the API in screen

Keep the existing manual screen workflow:

```sh
screen -S axesgarage-api
/home/pi/services/api/boot.sh
```

Detach with Ctrl-A, then D. Reattach with `screen -r axesgarage-api`.
Stop the foreground server with Ctrl-C before starting a replacement on the
same port. For a detached start after checking no existing API owns the port:

```sh
screen -dmS axesgarage-api /home/pi/services/api/boot.sh
screen -ls
```

The API does not automatically restart after reboot or a server failure.
Start it again using the same procedure. Cron resumes its logger schedule when
the cron service starts; it does not start the API.

The launcher creates its log directory. API logs are `logs/access.log` and
`logs/error.log`; keep the site's external log rotation. Extra arguments are
passed to Gunicorn, for example `./boot.sh --check-config`, which validates
configuration without starting the server.

Only `/system` is available; see the [API contract](api.md). `main:app`
remains an import-compatible entry point. The API starts no logger or history
process.

## Run the logger from cron

`log.sh` performs one sensor read and exits after committing the temperature
and humidity inserts together. It does not loop or run a scheduler, and it can
be called from any working directory. Keep the existing interval. Both current
deployments use this once-per-minute entry:

```cron
* * * * * { /home/pi/services/api/log.sh && /usr/bin/date -Is; } >> /home/pi/services/api/logs/logger.log 2>&1
```

The timestamp is printed only after the logger exits successfully, following
the paired inserts and commit. It is not independent row read-back. Errors go
to the same log. A simpler entry that logs errors without a success timestamp
can call `log.sh` directly with the same redirection.

Create the log directory before enabling the entry:

```sh
mkdir -p /home/pi/services/api/logs
```

Do not add a duplicate sensor entry. Preserve metaLogger and unrelated jobs.
Review `logs/logger.log` with `tail -n 20` and include it in the site's log
rotation policy. The adapter selects bus 1; contention and overlap prevention
are outside this update.

## Checks on the actual Pi

Before activation, install both extras and run:

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m pip check
bash -n boot.sh log.sh

# Sensor read only; pause its cron entry first to avoid contention.
.venv/bin/python test_sensor.py

# Database connection and grants; no sensor access or database write.
set -a
. ./.env
set +a
.venv/bin/python test_database.py

# Gunicorn configuration; does not start the API.
./boot.sh --check-config
```

The production logger accounts have INSERT-only access to
`measurement_reading` in the configured database. The database diagnostic uses `SHOW GRANTS`
by default and displays grants for operator inspection; it does not
automatically interpret permissions or require SELECT. Successful connection
and grant inspection do not prove an insert or commit will succeed.

An optional row read requires an account already permitted to SELECT:

```sh
.venv/bin/python test_database.py --read-row
```

Do not expand the production logger's privileges merely to run this option.
An empty table prints `None`; it is not a connection failure.
Running `log.sh`, `logger.py`, `python -m axe.logger`, or
`axesgarage-log` performs real inserts and is an operational action.

After activation, check the API locally and from another machine, substituting
the Pi's address:

```sh
curl --fail http://127.0.0.1:5000/system
curl --fail http://PI_ADDRESS:5000/system
```

Wait for a scheduled logger run and check its success timestamp and absence of
errors. Then have an operator with read access confirm both readings in the
live database under that Pi's channel IDs. This establishes that the scheduled
write reached the intended database and channels.

## Replacement and rollback

Prepare the approved source artifact and inspect current paths, cron,
processes, and configuration before changing the live installation.
The following examples use `/home/pi/services`; substitute the actual account
and directory on the destination.

1. Save a private crontab backup using a new filename for each replacement:

   ```sh
   umask 077
   crontab -l > /home/pi/services/.api-crontab-before-YYYYMMDD-HHMMSS
   ```

2. Use `crontab -e` to pause only the sensor entry. Preserve unrelated entries.
   Wait for active sensor invocations to finish; inspect processes before
   proceeding. Stop an existing API through its screen session with Ctrl-C.
   Recording is paused until the replacement is enabled.
3. Confirm `api_original` does not exist. If it already exists, choose another
   unused backup path and record it; do not overwrite a previous backup. Then:

   ```sh
   mv /home/pi/services/api /home/pi/services/api_original
   mkdir /home/pi/services/api
   ```

4. Extract the verified source into the new directory. Create its virtual
   environment at that final path. Migrate database settings and channel IDs
   privately into a mode-600 `.env`; preserve an existing `.env` or extract
   legacy embedded settings without displaying credentials. Do not copy the
   old virtual environment, logs, history, or private backups into the new
   installation; they remain available in `api_original`.
5. Complete installation and pre-activation checks above. Start the API and
   enable exactly one sensor cron entry when ready. Verify the network API,
   scheduled timestamp, and both database readings before removing any backup.

For rollback, pause the new sensor entry, wait for active invocations to finish,
and stop the new API. Preserve the new installation under another unused name,
then restore `api_original` to the exact original `api` path. Old virtual
environments and launchers may contain absolute paths and cannot reliably run
from the renamed backup directory.

Compare the saved crontab with the current one and restore only the relevant
sensor entry, preserving later unrelated changes. Start and verify the original
API. Rollback does not remove either installation or database readings.

## Transfer, artifact identity, and upgrade

Build one approved source archive and distribute the same file to both devices.
The source build includes approved working-tree files, including the sensor
adapter and tests even if not committed. A `git archive HEAD` export omits
uncommitted changes and is unsuitable when those changes are part of the
approved deployment.

Using an isolated build environment on the development machine:

```sh
python3 -m venv .venv-build
.venv-build/bin/python -m pip install build
.venv-build/bin/python -m build
tar -tzf dist/axesgarage_monitor-0.2.0.tar.gz
```

Inspect the archive before distribution. It should contain the package,
compatibility entry points, launchers, configuration example, documentation,
and tests, including new files approved for this deployment. It must exclude
private configuration, environments, logs, history, backups, and IDE settings.
The explicit package and manifest rules determine contents; review them when
adding source files.

Record an archive checksum on the development machine:

```sh
cd dist
shasum -a 256 axesgarage_monitor-0.2.0.tar.gz > axesgarage_monitor-0.2.0.tar.gz.sha256
```

Transfer both files, then verify the checksum on each Pi before extracting:

```sh
sha256sum --check axesgarage_monitor-0.2.0.tar.gz.sha256
tar -xzf axesgarage_monitor-0.2.0.tar.gz --strip-components=1 -C /home/pi/services/api
```

Record the artifact name, SHA-256, source revision when available, whether
approved uncommitted changes were included, deployment time, destination,
Python version, and validation result in the deployment record or a private
operational record. A revision alone does not identify uncommitted changes;
the archive checksum identifies the transferred source. It does not lock
transitive dependencies: record `pip freeze` privately on each destination
when exact environment reproduction is needed.

The build also creates an application wheel. For wheel-only installation:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install './axesgarage_monitor-0.2.0-py3-none-any.whl[api,logger]'
```

The wheel contains Python code, not the launch scripts, diagnostics, or `.env`
in the current directory. Export logger settings and use
`.venv/bin/axesgarage-log`; start the API with
`.venv/bin/python -m gunicorn --bind 0.0.0.0:5000 axe.api:app`.

Dependencies are installed for the destination interpreter and architecture.
Installation needs package-index access; offline transfer also needs matching
dependency wheels. An application wheel alone is not an offline dependency
bundle. After changing Python versions, recreate the environment and reinstall.
See [migration notes](migration.md) for the former layout.
