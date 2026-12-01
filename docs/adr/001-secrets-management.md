# ADR-001: Secrets Management with SOPS and age

* **Status:** Accepted
* **Date:** 2026-11-30
* **Deciders:** Homelab Maintainer
* **Scope:** `homelab-iac` (Ansible now; Terraform planned for Phase 3)

---

## Context

The `homelab-iac` repository manages homelab infrastructure and configuration as code—currently configuring Proxmox VE guests via **Ansible**, with declarative Proxmox VM/LXC provisioning via **Terraform** planned for **Phase 3**. Both tools require access to sensitive credentials (such as the Proxmox API token secret, service passwords, and WireGuard keys) that cannot be committed to Git in plaintext.

We need a single, version-controlled secrets workflow that:
* Works natively with both Ansible today and Terraform in Phase 3 without duplicating secrets.
* Produces clean, reviewable Git diffs during Pull Requests.
* Operates locally without requiring a separate external secrets server (which would create a circular dependency when bootstrapping the homelab from scratch).

---

## Decision

We will manage all repository secrets using **SOPS** paired with **age** asymmetric encryption, stored in a dedicated top-level `secrets/` directory.

### 1. Tooling: SOPS + age
* **SOPS** encrypts YAML values in place (`ENC[AES256_GCM,...]`) while leaving YAML key names readable in plaintext, allowing clean Git diffs during PR reviews without exposing secret values.
* **age** provides simple, modern asymmetric key encryption (`age1...` public key in `.sops.yaml`, `AGE-SECRET-KEY-1...` private key on the control workstation) without GPG's keyring and certificate management overhead.

### 2. Shared Single Source of Truth (`secrets/secrets.sops.yml`)
* **Ansible (Active):** Decrypts values on demand via the `community.sops.sops` lookup plugin (for Proxmox dynamic inventory authentication in `ansible/inventory/proxmox.yml`) and the `community.sops.load_vars` module with `no_log: true` inside playbooks (`ansible/playbooks/site.yml`).
* **Terraform (Planned — Phase 3):** Will consume the exact same `secrets/secrets.sops.yml` file at runtime via the `carlpett/sops` provider (`data "sops_file"`), eliminating secret duplication across tools.

### 3. Explicit Top-Level `secrets/` Folder Loaded on Purpose
* All encrypted secret files live in a top-level `secrets/` directory matched by `.sops.yaml` (`path_regex: (^|/)secrets/.*\.ya?ml$`) with every value encrypted (no `encrypted_regex` partial exclusions).
* Rather than placing encrypted files inside `ansible/group_vars/all/` where Ansible auto-loads every variable into every host's `hostvars` implicitly, placing `secrets/` at the repository root ensures secrets are **loaded explicitly on purpose** by the playbooks, inventory plugins, and future Phase 3 Terraform modules that actually need them.

### 4. Key Storage, Backups, and Break-Glass Policy
* **Primary Private Key:** Stored locally on the WSL2 control workstation at `~/.config/sops/age/keys.txt` (excluded from Git via `.gitignore`).
* **Actual Backup Setup:**
  * **Locally Hosted Vaultwarden:** Stored inside our self-hosted Vaultwarden instance (`vaultwarden` LXC) for convenient day-to-day access and cross-device recovery while the homelab is online.
  * **Secured USB Drive:** Stored offline on a physically secured USB drive so the `age` private key remains recoverable during cold-boot disaster recovery—even if the workstation and the Vaultwarden LXC are both offline at the same time.
* **No Break-Glass Key (For Now):** `.sops.yaml` currently encrypts to a single primary `age` recipient key without a separate secondary break-glass keypair. If a separate break-glass or CI/CD key is needed later, it can be added to `.sops.yaml` and rolled out via `sops updatekeys`.

---

## Alternatives Considered

| Option | Pros | Cons | Why Rejected |
| :--- | :--- | :--- | :--- |
| **Ansible Vault** | Built into `ansible-core` with zero extra binaries required. | Encrypts entire files as opaque blobs (unreadable Git diffs) and is Ansible-only—cannot be consumed natively by Terraform in Phase 3 without duplicating secrets. | Does not support a single shared secrets file across Ansible and Terraform; poor Git diff visibility. |
| **HashiCorp Vault / OpenBao** | Dynamic short-lived credentials, audit logs, and native Terraform/Ansible integrations. | High operational overhead for a single-operator homelab and introduces a chicken-and-egg bootstrapping problem if the Vault VM/LXC is offline during recovery. | Over-engineered for homelab scale and adds a runtime infrastructure dependency. |
| **SOPS + GPG** | Mature standard supported by SOPS across Linux distributions. | Clunky key management, keyring expiration headaches, and verbose key distribution compared to `age`. | `age` provides identical SOPS integration with a single-line key file and simpler backups. |
| **Git-crypt** | Transparent encryption/decryption on `git checkout` / `git commit`. | Operates at the full-file level rather than per-value, risks leaving plaintext files on disk if filters misconfigure, and is harder to inspect in PR diffs. | Per-value YAML encryption in SOPS is safer and cleaner for Pull Request reviews. |

---

## Consequences

### Positive
* **Single source of truth across phases:** Ansible uses `secrets/secrets.sops.yml` today, and Phase 3 Terraform will read the exact same file without migration or duplication.
* **Cold-boot disaster recovery:** Having the `age` key on a secured offline USB drive eliminates any chicken-and-egg dependency on the locally hosted Vaultwarden LXC during full homelab recovery.
* **Explicit blast radius:** Secrets are never blindly injected into all Ansible `hostvars`; playbooks must explicitly call `community.sops.load_vars` (with `no_log: true`).
* **CI & PR safety:** Encrypted files pass Gitleaks pre-commit and GitHub Actions PR scans while blocking accidental plaintext commits.

### Negative & Trade-offs
* **Key rotation requires re-encryption:** Adding a second `age` recipient key (such as a future break-glass key) requires running `sops updatekeys` across `secrets/`.
* **Manual sync on key rotation:** Because the primary key is backed up to both Vaultwarden and a secured USB drive, rotating the `age` keypair requires manually updating both backup locations.
* **Phase 3 Terraform state caution:** When Terraform is introduced in Phase 3, evaluated `data.sops_file` values will be stored in `terraform.tfstate`; state files must remain strictly gitignored.

---

## Verification

* Encrypted `proxmox_token_secret` inside `secrets/secrets.sops.yml` using `.sops.yaml` rules.
* Confirmed `ansible-inventory --list` authenticates against Proxmox VE via `lookup('community.sops.sops', ...)` without exposing secret values.
* Confirmed `ansible/playbooks/site.yml` decrypts `secrets/secrets.sops.yml` via `community.sops.load_vars` (`no_log: true`) and passes length assertion checks.
* Verified Gitleaks pre-commit and GitHub Actions PR checks pass on `secrets/secrets.sops.yml` while failing on unencrypted test secrets.
