# Application recovery exports

**Opt in per guest.** Review the live database, credential and data paths
first. No secrets belong in this repository. The desktop still pulls native
guest archives independently. The PVE timer keeps one encrypted rolling
export per enabled app on SSD1 even while the desktop sleeps. Desktop
history advances only on successful pulls.

1. Complete the [archive isolation checks](backup-exports.md). Install
   application.py inside each chosen guest as /usr/local/sbin/homelab-export,
   root-owned 0700. Provide a root-owned 0600 /etc/homelab-export.json.
   Use real paths without links or sockets. Examples to review:

       {"app":"vault","paths":["/var/lib/vaultwarden"]}
       {"app":"identity","database":"authentik","paths":["/opt/authentik-data","/absolute/path/to/secret-config"]}
       {"app":"crafty","paths":["/absolute/path/to/completed-world.zip"]}

   Vaultwarden uses SQLite online backup and integrity_check, excludes
   the live DB and sidecars and includes attachments and keys under the
   data root. Add any separate settings files. Authentik requires local
   PostgreSQL, runuser, pg_dump and pg_restore. Include its actual secret
   key configuration and media. Provision roles separately on restore.
   For the final cutover, pause application writes including file uploads.
2. For Crafty or AMP, use a game-native save with writes flushed, verify
   the archive and publish it atomically at a stable filename. Never point
   the exporter at a live world. Enable AMP only when its CT is running.
   A missing or older-than-six-hour save fails that export.
3. On PVE provision age, /etc/homelab-backup/recipient (the same public
   recipient with a trailing newline), prepare-apps.sh as root-only
   /usr/local/sbin/prepare-apps, the updated forced command and both
   homelab-export@ units in /etc/systemd/system. After daemon-reload, test
   each instance manually before enabling its timer. Check the service
   result and decrypt a test copy offline. Timers run at 00:15, 06:15,
   12:15 and 18:15. Disable individual timers during maintenance.
4. In WSL put one enabled name per line in ~/.config/homelab-backup/apps.
   A configured missing or stale export fails the pull. Restic includes
   the retrieved ciphertext in the infrastructure snapshot. Keep copies
   of both recovery keys. A new recipient requires refreshing every export.

For a drill decrypt to a private scratch directory, inspect tar members and
restore into an isolated guest. The database member is named database.
For SQLite restore it as db.sqlite3 in a clean directory without old WAL
files. For PostgreSQL use pg_restore against a fresh test database. Restore
the matching files from files/ with service ownership, verify attachments,
logins and world loads. Keep production networking and credentials isolated.
