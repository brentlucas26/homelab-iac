#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
export PATH="$HOME/.local/bin:$PATH"

echo "==> Updating and Installing pipx..."
sudo apt-get update -qq
sudo apt-get install -y -qq pipx
pipx ensurepath > /dev/null
echo -e "==> pipx installed successfully\n"

echo "==> Installing ansible-core and Proxmox dependencies..."
pipx install --quiet ansible-core==2.22.0 || true
pipx inject --quiet ansible-core proxmoxer requests
echo -e "==> ansible-core installed successfully\n"

echo "==> Installing ansible collections..."
ansible-galaxy install -r requirements.yml > /dev/null

echo "==> Running ansible-playbook..."
ansible-playbook -i inventory.ini playbook.yml
echo -e "==> ansible-playbook completed successfully\n"