# Optional encrypted off-site copy

No provider or account is enrolled. Use a free account with a hard quota
and no billing enabled. A dedicated Google Drive account is one option.
The backend must support [rclone quota queries](https://rclone.org/commands/rclone_about/).
An inaccessible remote, missing quota or failed inventory blocks the upload.
Do not use an unbounded metered account. The thresholds are estimates.

1. Complete a [desktop pull](desktop-backup.md). Install the pinned WSL
   binary with scripts/backup/install-rclone.sh and activate .venv.
2. Configure a dedicated remote named homelab-dr via rclone config. Protect
   its OAuth credentials and keep account recovery separate from Vaultwarden.
   Use a separate 0600 ~/.config/homelab-backup/offsite.password and retain
   it and the age identity independently offline.
3. Create ~/.config/homelab-backup/offsite-apps listing only approved
   ciphertext exports, one per line. Leave empty for infrastructure only.
   Supported optional names are vault, identity, crafty and amp. Enroll and
   verify each local export first. The four mandatory inputs are host,
   opnsense, switch and ap. No guest archives or media are selected.
4. Initialize the dedicated critical folder once, then inspect the plan.
   Only upload after confirming the destination and measured sizes.

```bash
python scripts/backup/offsite.py init
python scripts/backup/offsite.py plan
python scripts/backup/offsite.py upload
```

To opt in to uploads after scheduled pulls, create the empty marker
~/.config/homelab-backup/enable-offsite. Remove the marker to stop.
A cloud failure leaves the independent desktop copy intact. Review pull.log.
Projected usage triggers notices at 6 GB, warnings at 7 GB, critical at
8 GB and a stop at 9 GB, with separate checks on actual free quota.
Repeated randomized age encryption can grow history quickly. No remote
pruning is automated. Review retention and provider trash before resuming
if full. Keep an offline recovery path since writable cloud copies can
also be deleted.

For recovery, reauthorize the remote on a clean controller, list snapshots
with restic -r rclone:homelab-dr:critical and the offsite password file,
restore a specific ID to private scratch and test age decryption. Never
initialize over a repository you cannot read. Record the result and age
of the newest recovered export.
