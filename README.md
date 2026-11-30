# homelab-iac

Infrastructure-as-Code (IaC) repository for provisioning, configuring, and maintaining my Proxmox VE homelab using **Terraform**, **Ansible**, and **SOPS + age**.

---

## Architecture Overview

* **Hypervisor:** Proxmox VE (`homelab`) hosting LXC containers and VMs.
* **Networking:** 5-VLAN segmentation (`10.10.X.0/24`) managed by OPNsense with deterministic VMID-to-IP addressing, AdGuard Home + Unbound split-horizon DNS (`bloocus.us`), and scoped WireGuard egress for qBittorrent. See [`network.md`](network.md) for full details.
* **Configuration Management:** Ansible using the `community.proxmox` dynamic inventory plugin to query Proxmox guests and tags automatically.
* **Secrets Management:** Shared encrypted secrets in [`secrets/`](secrets/) encrypted at rest with **SOPS** and **age**, consumed directly by both Ansible and Terraform.

---

## Repository Structure

```text
homelab-iac/
├── .sops.yaml                  # SOPS encryption rules (targets secrets/*.yml)
├── network.md                  # VLANs, VMID-to-IP formula, VPN policy, and DNS conventions
├── README.md
├── secrets/
│   └── secrets.sops.yml        # Shared age-encrypted secrets (API tokens, passwords, keys)
├── ansible/
│   ├── ansible.cfg             # Inventory path, SOPS vars plugin, and SSH defaults
│   ├── inventory/
│   │   ├── inventory.ini       # Static local/control-node inventory
│   │   └── proxmox.yml         # Proxmox VE dynamic inventory configuration
│   ├── group_vars/             # Group-level variables
│   ├── playbooks/
│   │   └── site.yml            # Main configuration playbook
│   └── roles/                  # Reusable Ansible roles
└── terraform/                  # Proxmox VM & LXC provisioning (Terraform)
```

---

## Prerequisites

Install the following tools on your control machine (WSL2 / Linux):

* **Ansible** (`ansible-core` + `community.proxmox` and `community.sops` collections)
* **Python dependencies:** `proxmoxer` and `requests` (injected into the `ansible-core` `pipx` environment)
* **SOPS & age:** For encrypting and decrypting `secrets/secrets.sops.yml`
* **Terraform:** For declarative Proxmox guest provisioning

---

## Quick Start

### 1. Configure `age` Key
Ensure your private `age` key is available at `~/.config/sops/age/keys.txt` (or export `SOPS_AGE_KEY_FILE`):

```bash
export SOPS_AGE_KEY_FILE="\$HOME/.config/sops/age/keys.txt"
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

* `1XX` $\rightarrow$ **VLAN 10 (MGMT):** `10.10.10.1XX`
* `2XX` $\rightarrow$ **VLAN 20 (SERVICES):** `10.10.20.1XX`
* `3XX` $\rightarrow$ **VLAN 30 (DMZ):** `10.10.30.1XX`

Full firewall rules, DNS records, and VLAN details are documented in [`network.md`](network.md).
