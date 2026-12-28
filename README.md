# homelab-iac

I use **Ansible** to manage my OPNsense firewall and Proxmox VE homelab, with **SOPS + age** for secrets. Terraform provisioning is planned for Phase 3.

## Project status

**Phase 1 complete** · [OPNsense network foundation (PR #13)](https://github.com/brentlucas26/homelab-iac/pull/13)

Ansible manages the network on a dedicated HP t740. A repeat deployment reported `changed=0` on both the API and SSH targets. Live tests confirmed that IoT clients could reach the internet while management services stayed isolated.

**Phase 1.5 in progress** · [Backup coverage](docs/backup-inventory.md) · [Same-machine rebuild plan](docs/runbooks/disaster-recovery.md)

The Proxmox rebuild will reuse the existing hardware. Independent backups and timed restore drills are prerequisites for reinstalling the host.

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
├── pyproject.toml              # Controller and development dependencies
├── uv.lock                     # Resolved Python packages and hashes
├── docs/
│   ├── adr/
│   │   └── ...                 # Architecture decisions (001–008)
│   ├── runbooks/
│   ├── inventory.md
│   └── network.md              # VLANs, VMID-to-IP formula, VPN policy, and DNS conventions
├── scripts/
│   ├── bootstrap.sh            # Linux workstation setup
│   └── sync-controller.sh      # Shared controller setup for workstations and CI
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

## Quick Start

### 1. Set up the controller

From the repository root on Ubuntu or WSL2, run the following once per checkout.

```bash
./scripts/bootstrap.sh
```

Bootstrap installs missing system tools, SOPS 3.13.3 and the controller environment. It does not run playbooks or require decrypted secrets. It uses pipx to install uv if missing. If you already use uv, match the version in [.uv-version](.uv-version).

In each new shell, activate the project environment before following the runbooks.

```bash
export PATH="$HOME/.local/bin:$PATH"
source .venv/bin/activate
```

The controller uses Python 3.14.4 and ansible-core 2.22.0. Both local setup and CI run `./scripts/sync-controller.sh` to install [locked Python packages](uv.lock) and [pinned Galaxy collections](ansible/requirements.yml) under `.venv/`. Run it again after pulling dependency changes. Run Ansible from `ansible/` so it reads the project configuration.

If Galaxy returns HTTP 502, 503 or 504, setup retries once after five seconds. A second outage triggers installation from pinned upstream GitHub commits. Other errors stop setup. When changing a Galaxy release, also update the matching release commit in [the installer](scripts/install_collections.py) and run `python scripts/test_install_collections.py`.

To update Python dependencies, edit [pyproject.toml](pyproject.toml), run `uv lock` and review the lockfile diff. For collections, edit the exact versions or Git commit in `ansible/requirements.yml`. Then run these checks from the repository root.

```bash
./scripts/sync-controller.sh
python ansible/tests/test_opnsense.py -v
pre-commit run yamllint --all-files
pre-commit run ansible-lint --all-files
```

### 2. Configure `age` Key
Ensure your private `age` key is available at `~/.config/sops/age/keys.txt` (or export `SOPS_AGE_KEY_FILE`):

```bash
export SOPS_AGE_KEY_FILE="$HOME/.config/sops/age/keys.txt"
```

### 3. Verify Dynamic Inventory
From the `ansible/` directory, verify that Proxmox guests and SOPS secrets resolve properly:

```bash
cd ansible
ansible-inventory --list
```

### 4. Test Connectivity & Playbooks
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
