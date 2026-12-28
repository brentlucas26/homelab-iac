#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
[[ $(uname -sm) == "Linux x86_64" && -d .venv/bin ]]
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL https://github.com/restic/restic/releases/download/v0.18.1/restic_0.18.1_linux_amd64.bz2 -o "$tmp/restic.bz2"
echo "680838f19d67151adba227e1570cdd8af12c19cf1735783ed1ba928bc41f363d  $tmp/restic.bz2" | sha256sum -c -
python3 -c 'import bz2, sys, shutil; shutil.copyfileobj(bz2.open(sys.argv[1]), sys.stdout.buffer)' "$tmp/restic.bz2" > "$tmp/restic"
install -m755 "$tmp/restic" .venv/bin/restic
.venv/bin/restic version
