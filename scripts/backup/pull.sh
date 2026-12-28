#!/usr/bin/env bash
set -euo pipefail
umask 077
export PATH="$PWD/.venv/bin:$HOME/.local/bin:$PATH"
mkdir -p ~/.local/share/homelab-backup
exec >> ~/.local/share/homelab-backup/pull.log 2>&1
date -Is
python scripts/backup/desktop.py status || echo "WARNING: missing or stale desktop backup"
python scripts/backup/desktop.py pull
if [[ -f ~/.config/homelab-backup/enable-offsite ]]; then
  python scripts/backup/offsite.py upload
fi
