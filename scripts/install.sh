#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
command -v uv >/dev/null
if [ ! -x .venv/bin/python ]; then uv venv --python 3.12 .venv; fi
uv pip sync --python .venv/bin/python --require-hashes requirements.lock
uv pip install --python .venv/bin/python --no-deps packages/proteus_relay_service-0.1.3-py3-none-any.whl
bin/proteus --version
.venv/bin/proteus-relay --version
