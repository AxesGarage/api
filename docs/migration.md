# Migration from the original environment layout

The original repository mixed source code with a virtual environment:
`bin/`, `lib/`, `include/`, and `pyvenv.cfg` lived at the repository root.
Some launchers contained absolute paths to an older installation. Its
venv-generated `.gitignore` also hid application sources.

The current layout separates source from the generated `.venv/`. Package
metadata and dependency constraints live in `pyproject.toml`; the `api` and
`logger` extras can be installed independently or together. Root `main.py`
and `logger.py` preserve compatibility entry points; implementation lives
in `axe/`.

## Preserved behavior

- The API exposes `/system` with CPU temperature, uptime, and partition usage.
- It remains a foreground Gunicorn process started manually in screen.
- The logger performs a single read and paired database insert per cron run.
- Sensor reads select I2C bus 1 and retain CRC checking and up to five outer
  read attempts. No contention lock has been introduced.
- Temperature and clamped humidity go to the existing `measurement_reading`
  table together in one transaction. Channel defaults remain 1 and 2 and are
  configurable per Pi.
- Existing logs, history data, and private migration backups are retained.

## Sensor compatibility

The shared adapter supports HTU21-compatible and Si7021 devices. It recognizes
their supported reset-register values, allows 50 ms for Si7021 humidity
conversion, and closes the bus if initialization fails. Existing class and
entry-point names remain available.

Both compatibility paths were exercised on physical devices during the
2026-12-20 deployments. See the [deployment record](deployments.md) for the
hardware evidence and validation limits.

## Retired code and settings

The disabled sensor, history, relay-control, and login API handlers were
removed, along with the unused history background service. The API starts no
other process. Former `API_ACCESS_TOKEN`, `API_ADMIN_USER`, `API_ADMIN_PASS`,
`API_HISTORY_MAX`, and `API_HISTORY_DURATION` settings are no longer consumed.

Linux kernel statistics replace the uptime dependency. Flask-RESTful and relay
dependencies are no longer needed by the API. Existing `/system` field names
are preserved, including `partitions`, `usage`, and `uptime.minutes`.

Database settings formerly embedded in `logger.py` belong in a private
mode-600 `.env` or exported environment variables. The schema is unchanged.
Each device must supply its own settings and channel IDs. Do not distribute
private configuration or copy one Pi's channel IDs onto another blindly.

## Database diagnostic change

`test_database.py` now checks connection and grants by default, which works
with the production INSERT-only accounts. The former row-read behavior is
available explicitly through `--read-row`, requiring existing SELECT access.
Neither mode writes readings or proves that a future insert will succeed.
Final acceptance uses a scheduled write and independent operator read-back.

## Backups and replacement

Legacy migration backups may contain embedded database passwords. Keep them
private and out of source archives. Do not transfer the old environment,
history, logs, IDE settings, or private backups as application source.

Follow [replacement and rollback](deployment.md#replacement-and-rollback):
back up cron, pause only the sensor entry, wait for active reads to finish,
stop any old API, and preserve the old directory under an unused backup name.
Create the replacement environment at its final path.

On rollback, restore the old directory to its original path before using its
environment and launchers. Review cron restoration so unrelated changes are
preserved. Retain the previous installation until API, sensor, and scheduled
database operation have been verified.

Both deployed Pis have migrated to Trixie and Python 3.13.5. Python 3.9 remains
a compatibility target. An OS/Python upgrade still requires a newly created
environment, not a copied one.
