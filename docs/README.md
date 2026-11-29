# Homelab Infrastructure as Code (IaC)

Automated configuration management and infrastructure provisioning for my Proxmox VE homelab using **Ansible** and **Ansible Vault**.

## Overview

This repository automates software setup, configuration, and maintenance across Proxmox LXC containers and VMs. It uses the `community.proxmox` dynamic inventory plugin to automatically discover running containers, resolve their IPv4 addresses (including DHCP leases across VLANs), and groups them by Proxmox tags.

### Key Features
* **Dynamic Inventory:** Automatically pulls running LXC containers and maps `ansible_host` directly from Proxmox network facts.
* **Single-Command Bootstrap:** `bootstrap.sh` handles `pipx`, `ansible-core`, Python dependencies (`proxmoxer`, `requests`), and Galaxy collections on a fresh Linux environment.
* **Encrypted Secrets:** Sensitive credentials are encrypted with `ansible-vault`

---

## Prerequisites

1. **Proxmox API Token:**
   * A dedicated `ansible@pve` user with `PVEAuditor` (for read-only inventory)
   * An API token (e.g., `automation`) with privilege separation disabled or appropriate ACLs assigned.
2. **Control Node:**
   * Debian/Ubuntu Linux (or WSL2) with `sudo` access and SSH connectivity to the Proxmox host and LXC subnets.

---

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone https://github.com/brentlucas26/homelab-iac.git
   cd homelab-iac
   ```

2. **Run the bootstrap script:**
   Installs `pipx`, `ansible-core`, `proxmoxer`, `requests`, and all collections defined in `requirements.yml`, then launches the playbook (prompting for your Vault password):
   ```bash
   chmod +x bootstrap.sh
   ./bootstrap.sh
   ```

---
