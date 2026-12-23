# Desktop pull from ThePowerhouse

Only enable after [isolating archives and configuring exports](backup-exports.md).
Install this branch's updated source.py on PVE using the same forced key.
The list matches the 29 covered guests at audit. Stopped 125 and 126 remain
uncovered. Review the source exclusion and desktop EXPECTED set together
when coverage changes. New guests cause a failed pull until reviewed.

In desktop WSL, use a dedicated long random password file at
~/.config/homelab-backup/desktop.password (0600). Store a separate offline
copy. Keep the age identity too. Never use a repository inside Git.
Restrict the destination with Windows ACLs. Use a stable reviewed checkout
for scheduled jobs since WSL runs its scripts as your account.

```bash
source .venv/bin/activate
scripts/backup/install-restic.sh
python scripts/backup/desktop.py init  # once, empty dedicated repository
bash scripts/backup/pull.sh
python scripts/backup/desktop.py status
python scripts/backup/desktop.py plan-retention
```

Use Windows PowerShell to inspect register-task.ps1 with -WhatIf, then
register only after a successful noninteractive pull. Confirm the distro
name with wsl -l -q. The task runs five minutes after login and at 17:00,
with three retries. It needs unattended access to both SSH keys and authorized
firewall become. No passwords belong in task arguments. Disable the task
before changing branches. Check ~/.local/share/homelab-backup/pull.log
and Task Scheduler results. Status fails after 36 hours without success.

The pull streams completed archives directly into Restic 0.18.1. The budget
check estimates 500 GB including pending archives and 1 GB overhead, with
10 GB reserved on D:. It is not a filesystem quota. Review retention output
and restore a sample before explicitly using apply-retention, which prunes
this dedicated repository to two snapshots per tag. Never run it during a
rebuild. No scheduled deletion. Keep the PVE originals.

For recovery use restic with the same --repo and --password-file arguments
as desktop.py, list snapshots by tag, then restore a specific ID to private
scratch storage. Guest files retain native vzdump names. Test integrity
before using the PVE restore wizard on an unused ID with networking isolated.
