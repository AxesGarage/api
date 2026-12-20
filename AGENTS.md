# Repository Guidelines

## Project Structure & Module Organization

- `axe/api.py` and `axe/system.py` implement the system-only Flask API.
- `axe/logger.py` records one HTU21/Si7021 reading per cron invocation; `axe/util.py`
  and `axe/htu21_bus.py` provide formatting and sensor helpers.
- Root `main.py` and `logger.py` preserve compatibility entry points.
- `tests/` contains automated tests. Root `test_sensor.py` and
  `test_database.py` are manual Pi diagnostics.
- `pyproject.toml` defines packaging and separate `api`/`logger` dependency
  extras. `docs/` covers deployment, API contracts, and migration.

## Build, Test, and Development Commands

Run from the repository root:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install '.[api,logger]'
.venv/bin/python -m unittest discover -s tests -v
bash -n boot.sh log.sh
.venv/bin/python -m pip check
```

These commands create an environment, install both components, run tests, check
shell syntax, and verify dependencies. Start the API with `./boot.sh` inside
`screen` on the Pi. `./log.sh` performs real database inserts; cron normally
runs it. Build archives with `.venv-build/bin/python -m build` after preparing
that environment and installing `build`; see `docs/deployment.md`.

## Coding Style & Naming Conventions

Use four-space Python indentation, `snake_case` functions and variables,
`CamelCase` classes, and uppercase constants. Preserve existing compatibility
names when changing internals. Keep syntax compatible with Python 3.9 and keep
sensor/database imports out of API initialization. No formatter or Python
linter is currently configured.

## Testing Guidelines

Use standard-library `unittest`, `tests/test_*.py`, and `test_*` methods. Mock
system files, sensors, and database connections; automated tests must not touch
live hardware or write real data. Cover changed runtime behavior, especially
API contracts and transaction rollback. No numeric coverage threshold is
configured. Validate clean installation and tests under Python 3.9 and 3.13
when changing dependencies or packaging.

## Commit & Pull Request Guidelines

History uses short descriptive subjects, such as “Package system API and cron
logger for Python 3.9 and 3.13”; no mandatory prefix scheme is established.
Keep commits focused. PRs should describe the problem, resulting behavior,
validation, and hardware limitations; link relevant issues and update affected
documentation. Agents should stage, commit, push, or open PRs only when
requested. Use `gh` for GitHub operations.

## Security & Configuration

Keep database settings in private `.env` files with mode `600`; distribute only
`.env.example`. Never commit environments, credentials, logs, history data,
backups, or IDE settings. Preserve existing local data during cleanup.
