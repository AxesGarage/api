#!/bin/bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
config_file="${AXESGARAGE_CONFIG:-$script_dir/.env}"
if [[ -f "$config_file" ]]; then
    set -a
    source "$config_file"
    set +a
fi

venv_dir="${AXESGARAGE_VENV:-$script_dir/.venv}"
log_dir="${API_LOG_DIR:-$script_dir/logs}"
mkdir -p -- "$log_dir"
exec "$venv_dir/bin/python" -m gunicorn \
    --chdir "$script_dir" \
    --bind "${API_BIND:-0.0.0.0:5000}" \
    --access-logfile "$log_dir/access.log" \
    --error-logfile "$log_dir/error.log" \
    "$@" axe.api:app
