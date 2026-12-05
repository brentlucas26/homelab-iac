# homelab-iac

Infrastructure-as-Code (IaC) repository for provisioning, configuring, and maintaining my Proxmox VE homelab using **Terraform**, **Ansible**, and **SOPS + age**.

---

## Architecture Overview

* **Hypervisor:** Proxmox VE (`homelab`) hosting LXC containers and VMs.
* **Networking:** 5-VLAN segmentation (`10.10.X.0/24`) managed by OPNsense with deterministic VMID-to-IP addressing, AdGuard Home + Unbound split-horizon DNS (`bloocus.us`), and scoped WireGuard egress for qBittorrent. See [`docs/network.md`](docs/network.md) for full details.
* **Configuration Management:** Ansible using the `community.proxmox` dynamic inventory plugin to query Proxmox guests and tags automatically.
* **Secrets Management:** Shared encrypted secrets in [`secrets/`](secrets/) encrypted at rest with **SOPS** and **age** (see [`ADR-001`](docs/adr/001-secrets-management.md)), consumed by Ansible today and Terraform in Phase 3.

---

## Repository Structure

```text
homelab-iac/
├── .sops.yaml                  # SOPS encryption rules (targets secrets/*.yml)
├── README.md
├── docs/
│   ├── adr/
│   │   └── 001-secrets-management.md
│   ├── inventory.md
│   └── network.md              # VLANs, VMID-to-IP formula, VPN policy, and DNS conventions
├── scripts/
│   └── bootstrap.sh            # Control-node setup script (SOPS, age, Ansible)
├── secrets/                    # Age-encrypted secrets (API tokens, passwords, keys)
│   ├── proxmox.sops.yml
|   └── opnsense.sops.yml
├── ansible/
│   ├── ansible.cfg             # Inventory path and SSH defaults
│   ├── requirements.yml        # Required Ansible Galaxy collections
│   ├── inventory/
│   │   ├── group_vars/         # Group-level variables
│   │   ├── inventory.ini       # Static local/control-node inventory
│   │   └── proxmox.yml         # Proxmox VE dynamic inventory configuration
│   ├── playbooks/
│   │   └── site.yml            # Main configuration playbook
│   └── roles/                  # Reusable Ansible roles
└── terraform/                  # Proxmox VM & LXC provisioning (Planned — Phase 3)
```

---

## Prerequisites

Install the following tools on your control machine (WSL2 / Linux):

* **Ansible** (`ansible-core` + `community.proxmox`, `community.sops` and `community.opnsense` collections)
* **Python dependencies:** `proxmoxer` and `requests` (injected into the `ansible-core` `pipx` environment)
* **SOPS & age:** For encrypting and decrypting `secrets/secrets.sops.yml`
* **Terraform:** For declarative Proxmox guest provisioning *(Planned — Phase 3)*

---

## Quick Start

### 1. Configure `age` Key
Ensure your private `age` key is available at `~/.config/sops/age/keys.txt` (or export `SOPS_AGE_KEY_FILE`):

```bash
export SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/keys.txt"
```

### 2. Verify Dynamic Inventory
From the `ansible/` directory, verify that Proxmox guests and SOPS secrets resolve properly:

```bash
cd ansible
ansible-inventory --list
```

### 3. Test Connectivity & Playbooks
Ping running Proxmox LXC containers and run a dry-run (`--check`) of the main playbook:

```bash
ansible all -u root -m ping
ansible-playbook playbooks/site.yml --check --diff
```

---

## Managing Secrets

All sensitive values (Proxmox API tokens, service credentials, WireGuard keys) live in `secrets/secrets.sops.yml` and are safe to commit to Git while encrypted.

* **Edit encrypted secrets in place:**
  ```bash
  sops secrets/secrets.sops.yml
  ```
* **View decrypted contents in stdout (without writing plaintext to disk):**
  ```bash
  sops -d secrets/secrets.sops.yml
  ```

---

## Network & IP Conventions

Guest IPs are deterministically derived from their 3-digit Proxmox **VMID** (`10.10.<first_digit * 10>.<100 + last_two_digits>`):

* `1XX` → **VLAN 10 (MGMT):** `10.10.10.1XX`
* `2XX` → **VLAN 20 (SERVICES):** `10.10.20.1XX`
* `3XX` → **VLAN 30 (DMZ):** `10.10.30.1XX`

Full firewall rules, DNS records, and VLAN details are documented in [`docs/network.md`](docs/network.md).
