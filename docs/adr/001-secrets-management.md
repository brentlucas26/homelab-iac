# ADR-001: Secrets Management with SOPS and age

* **Status:** Accepted
* **Date:** 2026-11-30
* **Deciders:** Homelab Maintainer
* **Scope:** `homelab-iac` (Terraform & Ansible)

---

## Context

The `homelab-iac` repository manages Proxmox VE provisioning (via Terraform) and guest configuration (via Ansible) in a Git-tracked repository. Both tools require access to sensitive credentials—such as the Proxmox API token secret, service passwords, and WireGuard keys—which cannot be committed in plaintext.

Previously, `ansible-vault` was evaluated, which encrypts files exclusively for Ansible. However, using `ansible-vault` would force credentials to be duplicated and maintained separately for Terraform, increasing drift and rotation overhead. We need a single, version-controlled secrets workflow that works natively with both Terraform and Ansible, produces clean Git diffs, and avoids running an external secrets server (such as HashiCorp Vault) that would create a circular dependency during homelab bootstrapping.

---

## Decision

We will manage all repository secrets using **Mozilla/getsops SOPS** paired with **age** asymmetric encryption, stored in a dedicated top-level `secrets/` directory.

### 1. Tooling: SOPS + age
* **SOPS** encrypts YAML values in place (`ENC[AES256_GCM,...]`) while leaving YAML key names unencrypted, making Git diffs readable during Pull Request reviews without exposing secret values.
* **age** provides simple, modern asymmetric key encryption (`age1...` public key in `.sops.yaml`, `AGE-SECRET-KEY-1...` private key on the control machine) without the certificate management or keyring complexity of GPG.

### 2. Shared Single Source of Truth (`secrets/secrets.sops.yml`)
* **Terraform** reads and decrypts `secrets/secrets.sops.yml` at runtime via the `carlpett/sops` provider (`data "sops_file"`).
* **Ansible** decrypts values on demand via the `community.sops.sops` lookup plugin (for dynamic inventory authentication in `ansible/inventory/proxmox.yml`) and the `community.sops.load_vars` module with `no_log: true` inside playbooks (`ansible/playbooks/site.yml`).
* Credentials are defined once and rotated in one place.

### 3. Explicit Top-Level `secrets/` Folder Loaded on Purpose
* All encrypted secret files live in a top-level `secrets/` directory matched by `.sops.yaml` (`path_regex: (^|/)secrets/.*\.ya?ml$`) with every value encrypted (no `encrypted_regex` partial exclusions).
* Rather than placing encrypted files inside `ansible/group_vars/all/` where Ansible auto-loads every variable into every host's `hostvars` implicitly, placing `secrets/` at the repository root ensures secrets are **loaded explicitly on purpose** by the playbooks, inventory plugins, and Terraform modules that actually need them.

### 4. Key Storage, Backups, and Break-Glass Policy
* **Primary Private Key:** Stored locally on the control workstation at `~/.config/sops/age/keys.txt` (excluded from Git via `.gitignore`).
* **Off-Host Backups:** The `age` private key (`keys.txt`) is backed up offline in a secure password manager / encrypted offline storage so the repository remains recoverable if the workstation is lost or rebuilt.
* **No Break-Glass Key (For Now):** `.sops.yaml` currently encrypts to a single primary `age` recipient key without a separate secondary break-glass keypair. Adding a second recipient key later only requires updating `.sops.yaml` and running `sops updatekeys` across `secrets/`.

---

## Consequences

### Positive
* **Zero secret duplication:** Terraform and Ansible consume the exact same encrypted YAML file.
* **No external infrastructure dependency:** Decryption happens locally via a standalone CLI binary and a single key file—no external Vault server is required to bootstrap Proxmox from scratch.
* **Explicit blast radius:** Secrets are never blindly injected into all Ansible `hostvars`; playbooks must explicitly call `community.sops.load_vars` (with `no_log: true`).
* **Safe public/remote Git hosting:** Encrypted files pass Gitleaks CI scans and can be safely pushed to GitHub.

### Negative & Trade-offs
* **Manual re-encryption for key rotation:** Adding a second `age` key (e.g., for CI/CD or a break-glass recovery key) requires running `sops updatekeys` against existing files in `secrets/`.
* **Single point of key recovery:** Without a separate break-glass key configured in `.sops.yaml`, losing both the workstation `keys.txt` file and its password-manager backup would render `secrets/secrets.sops.yml` unrecoverable.
* **Terraform state sensitivity:** Even though `secrets/secrets.sops.yml` is encrypted at rest, Terraform writes evaluated `data.sops_file` values into `terraform.tfstate`; state files must remain strictly gitignored and stored securely.

---

## Verification

* Encrypted `proxmox_token_secret` inside `secrets/secrets.sops.yml` using `.sops.yaml` rules.
* Confirmed `ansible-inventory --list` authenticates against Proxmox VE via `lookup('community.sops.sops', ...)` without exposing secrets.
* Confirmed `ansible/playbooks/site.yml` decrypts `secrets/secrets.sops.yml` via `community.sops.load_vars` (`no_log: true`) and passes length assertion checks.
* Verified Gitleaks pre-commit and GitHub Actions PR checks pass on `secrets/secrets.sops.yml` while blocking unencrypted credentials.
