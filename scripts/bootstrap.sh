#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"

if ! command -v age >/dev/null || ! command -v curl >/dev/null ||
   ! command -v git >/dev/null || ! command -v pipx >/dev/null; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq pipx age curl git
fi

version=3.13.3
if [[ $(sops --version --check-for-updates=false 2>/dev/null | awk 'NR == 1 {print $2}') != "$version" ]]; then
  arch=$(dpkg --print-architecture)
  case "$arch" in
    amd64) sha=e5bec3346a873ae91d871550f3e698c1aad962aff462a080e40f25fde17fef6b ;;
    arm64) sha=53b0abacd38ef1b12a66d6c100956691b9cefce018d91f81e73ddf7438b94d77 ;;
    *) echo "Unsupported SOPS architecture: $arch" >&2; exit 1 ;;
  esac
  tmp=$(mktemp)
  trap 'rm -f "$tmp"' EXIT
  curl -fsSL -o "$tmp" "https://github.com/getsops/sops/releases/download/v$version/sops-v$version.linux.$arch"
  echo "$sha  $tmp" | sha256sum --check
  install -Dm755 "$tmp" "$HOME/.local/bin/sops"
fi

./scripts/sync-controller.sh
echo 'Controller ready. Run: export PATH="$HOME/.local/bin:$PATH"; source .venv/bin/activate'
