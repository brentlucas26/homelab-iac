# homelab-iac

I use **Ansible** to manage my OPNsense firewall and Proxmox VE homelab, with **SOPS + age** for secrets. Terraform provisioning is planned for Phase 3.

## Project status

**Phase 1 complete** · [OPNsense network foundation (PR #13)](https://github.com/brentlucas26/homelab-iac/pull/13)

Ansible manages the network on a dedicated HP t740. A repeat deployment reported `changed=0` on both the API and SSH targets. Live tests confirmed that IoT clients could reach the internet while management services stayed isolated.

---

## Architecture Overview

* **Hypervisor:** Proxmox VE (`homelab`) hosting LXC containers and VMs.
* **Networking:** OPNsense routes between isolated networks, including a temporary LEGACY VLAN that preserves existing Proxmox guest addresses. Unbound handles DNS resolution and DNSBL filtering. Dnsmasq serves DHCPv4. See the [network architecture](docs/network.md).
* **Configuration Management:** Ansible using the `community.proxmox` dynamic inventory plugin to query Proxmox guests and tags automatically.
* **Secrets Management:** Ansible reads encrypted credentials from [`secrets/`](secrets/). See [ADR-001](docs/adr/001-secrets-management.md) for the SOPS and age setup.

---

## Repository Structure

```text
homelab-iac/
├── .sops.yaml                  # SOPS encryption rules (targets secrets/*.yml)
├── README.md
├── docs/
│   ├── adr/
│   │   └── ...                 # Architecture decisions (001–007)
│   ├── runbooks/
│   ├── inventory.md
│   └── network.md              # VLANs, VMID-to-IP formula, VPN policy, and DNS conventions
├── scripts/
│   └── bootstrap.sh            # Control-node setup script (SOPS, age, Ansible)
├── secrets/                    # Age-encrypted secrets (API tokens, passwords, keys)
│   ├── proxmox.sops.yml
│   └── opnsense.sops.yml
├── ansible/
│   ├── ansible.cfg             # Inventory path and SSH defaults
│   ├── requirements.yml        # Required Ansible Galaxy collections
│   ├── inventory/
│   │   ├── group_vars/         # Group-level variables
│   │   ├── hosts.yml           # Control node and OPNsense targets
│   │   └── proxmox.yml         # Proxmox VE dynamic inventory configuration
│   ├── playbooks/
│   │   ├── opnsense.yml        # Configure and verify the t740
│   │   ├── legacy-check.yml    # Validate migration inventory offline
│   │   └── site.yml            # Main configuration playbook
│   └── roles/                  # Reusable Ansible roles
└── terraform/                  # Proxmox VM & LXC provisioning (Planned — Phase 3)
```

---

## Prerequisites

Install the following tools on your control machine (WSL2 / Linux):

* **Ansible** (`ansible-core` 2.22.0 and the collections in [requirements.yml](ansible/requirements.yml), including `oxlorg.opnsense`)
* **Python dependencies:** `proxmoxer`, `requests`, `netaddr` and `lxml` (injected into the `ansible-core` `pipx` environment)
* **SOPS & age:** For encrypting and decrypting `secrets/proxmox.sops.yml` and `secrets/opnsense.sops.yml`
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

Proxmox and OPNsense credentials are stored in separate SOPS files. Run these commands from the **repository root** and choose the file for the service you need.

Edit credentials in place with SOPS.

```bash
sops edit secrets/proxmox.sops.yml
sops edit secrets/opnsense.sops.yml
```

To inspect credentials in a private terminal, decrypt to standard output. Keep the output out of logs and commit only encrypted files.

```bash
sops decrypt secrets/proxmox.sops.yml
sops decrypt secrets/opnsense.sops.yml
```

---

## Network & IP Conventions

Outside the temporary LEGACY network, the planned guest IPs are derived from their 3-digit Proxmox **VMID** (`10.10.<first_digit * 10>.<100 + last_two_digits>`):

* `1XX` → **VLAN 10 (MGMT):** `10.10.10.1XX`
* `2XX` → **VLAN 20 (SERVICES):** `10.10.20.1XX`
* `3XX` → **VLAN 30 (DMZ):** `10.10.30.1XX`

Full firewall rules, DNS records, and VLAN details are documented in [`docs/network.md`](docs/network.md).
