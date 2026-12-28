#!/usr/bin/env bash
# Synthetic recovery drill. No infrastructure, real keys or accounts.
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
export PATH="$PWD/.venv/bin:$PATH"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
export HOME="$scratch" XDG_CACHE_HOME="$scratch/cache" RCLONE_CONFIG="$scratch/rclone.conf"
export RESTIC_PASSWORD_FILE="$scratch/password" RESTIC_REPOSITORY="$scratch/local"
printf 'fixture-%s\n' "$RANDOM" > "$RESTIC_PASSWORD_FILE"
conf="$HOME/.config/homelab-backup"
mkdir -p "$conf"
age-keygen -o "$scratch/key" 2>/dev/null
age-keygen -y "$scratch/key" > "$conf/recipient"
printf '<opnsense><interfaces/></opnsense>' > "$scratch/config"
base64 -w0 "$scratch/config" | python scripts/backup/export.py opnsense
dir="$HOME/.local/share/homelab-backup/exports"
restic init -q
restic backup --tag infra "$dir" -q
restic backup --tag ct-999 --stdin-filename archive.zst --stdin-from-command -q -- printf fixture
if restic backup --tag broken --stdin-from-command -q -- sh -c 'printf partial; exit 9' 2>/dev/null; then
  echo "interrupted stream succeeded unexpectedly" >&2
  exit 1
fi
restic snapshots --json | python -c 'import json,sys; assert sorted(s["tags"][0] for s in json.load(sys.stdin)) == ["ct-999","infra"]'
restic check --read-data -q
restic restore latest --tag ct-999 --target "$scratch/output" -q
[[ $(cat "$scratch/output/archive.zst") == fixture ]]
restic restore latest --tag infra --target "$scratch/output" -q
age -d -i "$scratch/key" "$scratch/output$dir/opnsense.age" | cmp - "$scratch/config"
echo "PASS: desktop recovery and interrupted producer"
# rclone local backend exercises the remote protocol without a cloud account.
printf '[fixture]\ntype = local\n' > "$RCLONE_CONFIG"
export RESTIC_REPOSITORY="rclone:fixture:$scratch/remote"
restic init -q
restic backup --tag critical "$dir" -q
restic check --read-data -q
restic restore latest --target "$scratch/retrieved" -q
age -d -i "$scratch/key" "$scratch/retrieved$dir/opnsense.age" | cmp - "$scratch/config"
echo "PASS: rclone local backend, Restic and age round trip"
touch "$scratch/drill-marker"
unset RESTIC_REPOSITORY RESTIC_PASSWORD_FILE
python tests/backup/pull_fixture.py
