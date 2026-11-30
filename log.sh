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
cd -- "$script_dir"
exec "$venv_dir/bin/python" -m axe.logger
