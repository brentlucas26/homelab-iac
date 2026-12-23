#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

version=$(<.uv-version)
if ! command -v uv >/dev/null; then
  pipx install "uv==$version"
fi
if [[ $(uv --version) != "uv $version" && $(uv --version) != "uv $version "* ]]; then
  echo "Expected uv $version. Update your uv installation to match .uv-version." >&2
  exit 1
fi

uv sync --locked
cd ansible
../.venv/bin/ansible-galaxy collection install --force -r requirements.yml -p ../.venv/collections
