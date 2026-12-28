#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ $(uname -sm) == "Linux x86_64" && -d .venv/bin ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL https://downloads.rclone.org/v1.70.3/rclone-v1.70.3-linux-amd64.zip -o "$tmp/rclone.zip"
echo "7d69057e69385f6514a9684c7eaa424d972096b130284bb34dd967c4ed4f9dad  $tmp/rclone.zip" | sha256sum -c -
python3 -c 'import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read("rclone-v1.70.3-linux-amd64/rclone"))' "$tmp/rclone.zip" > "$tmp/rclone"
install -m755 "$tmp/rclone" .venv/bin/rclone
.venv/bin/rclone version
