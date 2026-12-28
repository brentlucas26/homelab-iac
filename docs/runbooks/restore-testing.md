# Recovery drills and evidence

The [same-machine rebuild gates](disaster-recovery.md) still apply. A fixture
pass cannot certify a real backup. Keep raw logs, keys, screenshots with
secrets, archive contents and disk serials out of Git.

## Repeatable offline drill

After controller setup install age and the pinned Restic and rclone binaries
using the desktop and off-site runbooks. Run from the repository root.

```bash
source .venv/bin/activate
python -m unittest discover -s tests/backup -v
bash tests/backup/drill.sh
```

The drill generates a throwaway age identity, synthetic XML and archive
payload, uses two temporary repositories and rclone's local backend, checks
all data, restores into scratch paths and compares plaintext byte for byte.
A failing producer must not create a snapshot. No production keys or network
are required. The archive payload only tests transport, not PVE recovery.

## Live acceptance work (pending)

Use a trusted controller, private scratch space and a disconnected test
network. Do not start duplicate guest identities on the LAN. Never attach
production bind mounts, physical devices, tunnels or writable storage.
Keep the original archives intact. Abort if isolation or capacity is unclear.

1. **Desktop retrieval.** With the original host unavailable to the test
   client, select an explicit snapshot ID from the dedicated repository.
   Check the repository with restic check --read-data, then restore into
   a new empty private directory. Confirm checksums and decrypt with the
   separately stored age identity. Repeat from off-site using its separate
   password. Recover using offline credentials without SSO or Vaultwarden.
2. **Native CT fallback.** Inspect the restored archive config and select
   an unused ID and isolated scratch storage. Restore without starting.
   Remove production mounts, passthrough and network links from the test
   copy. Verify the boot, a representative file and application health
   through the console. Record elapsed time including transfer.
3. **Vaultwarden and Authentik.** Follow [application recovery](application-backups.md).
   Use disposable local instances with outbound traffic disabled. Check
   SQLite integrity, test a vault login and attachment retrieval, restore
   PostgreSQL and verify a local identity login. Stop on missing keys.
4. **OPNsense.** Use a disposable VM with matching firmware and detached
   virtual switches. Confirm console access, import the decrypted full XML,
   remap physical NICs to virtual ones and reboot. Verify test DHCP and DNS,
   deny IoT access to management and confirm admin access from a test client.
   Never run the production playbook against this VM.
5. **Close out.** Stop the test instances, confirm their IDs and scratch
   paths, and remove only drill resources. Record failures and repeat after
   fixes. Time the clean install and fallback separately before booking a
   maintenance window.

| Evidence | Result | Recovery point / duration |
|---|---|---|
| Synthetic encrypted restore and interrupted stream | Passed locally | Fixture only |
| Independent file and off-site restore | Pending | — |
| Isolated CT and service recovery | Pending | — |
| Identity, vault and attachment restore | Pending | — |
| Isolated t740 configuration recovery | Pending | — |
| Rehearsed clean rebuild and native fallback | Pending | — |

For each live pass record date, source snapshot, version, measured data loss,
elapsed time, validation result and any blockers in a private recovery log.
Publish only redacted timing and outcomes. Rehearse after layout changes.
