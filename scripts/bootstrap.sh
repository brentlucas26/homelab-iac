#!/usr/bin/env bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
export PATH="$HOME/.local/bin:$PATH"

echo "==> Updating and installing system packages (pipx, age, curl)..."
sudo apt-get update -qq
sudo apt-get install -y -qq pipx age curl
pipx ensurepath > /dev/null
echo -e "==> System packages installed successfully\n"

echo "==> Installing SOPS..."
if ! command -v sops &> /dev/null; then
  ARCH=$(dpkg --print-architecture)
  SOPS_VERSION=$(curl -fsSL https://api.github.com/repos/getsops/sops/releases/latest | grep -o '"tag_name": *"[^"]*"' | cut -d'"' -f4)
  curl -fsSL -o /tmp/sops "https://github.com/getsops/sops/releases/download/${SOPS_VERSION}/sops-${SOPS_VERSION}.linux.${ARCH}"
  chmod +x /tmp/sops
  mkdir -p "$HOME/.local/bin"
  mv /tmp/sops "$HOME/.local/bin/sops"
fi
echo -e "==> SOPS $(sops --version | awk '{print $2}') ready\n"

echo "==> Installing ansible-core and Proxmox dependencies..."
pipx install --quiet --force ansible-core==2.22.0
pipx inject --quiet ansible-core proxmoxer requests httpx lxml netaddr
echo -e "==> ansible-core installed successfully\n"

echo "==> Installing Ansible collections..."
cd "$(dirname "$0")/../ansible"
ansible-galaxy collection install -r requirements.yml > /dev/null
echo -e "==> Collections installed successfully\n"

echo "==> Running site.yml playbook..."
ansible-playbook playbooks/site.yml
echo -e "==> Playbook completed successfully\n"
