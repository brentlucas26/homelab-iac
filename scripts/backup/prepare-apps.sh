#!/usr/bin/env bash
# PVE timer. Encrypt before writing to SSD1. Only the public recipient lives here.
set -euo pipefail
umask 077
cd /mnt/SSD1/backups
mountpoint -q /mnt/SSD1
[[ $(pwd -P) == /mnt/SSD1/backups && $(stat -c %u:%a .) == 0:700 ]]
mkdir -p apps
read -r recipient < /etc/homelab-backup/recipient
[[ "$recipient" == age1* ]]
case "${1:-}" in
  vault) id=140 ;;
  identity) id=120 ;;
  crafty) id=123 ;;
  amp) id=100 ;;
  *) exit 2 ;;
esac
tmp=$(mktemp apps/.export.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
timeout 45m pct exec "$id" -- /usr/local/sbin/homelab-export "$1" |
  age -r "$recipient" > "$tmp"
mv -T "$tmp" "apps/$1.age"
