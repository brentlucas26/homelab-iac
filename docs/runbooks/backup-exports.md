# Infrastructure exports

These steps are opt-in. No job is attached to site.yml. Use the desktop WSL
checkout, activate .venv and keep recovery material outside this repository.

1. On the PVE console verify the SSD1 mount and record existing permissions.
   Remove access to the backups subtree from all guest mounts. Prefer narrow
   bind mounts for just the required media directories. After checking for non-root consumers, restrict the
   root-owned backups parent to 0700. The pull helper requires this even
   with narrow mounts. Repeat the [eight access checks](disaster-recovery.md)
   and test the next scheduled backup. Revert a broken mount from the saved
   guest config while keeping archives private. Do not export until isolated.
2. Install scripts/backup/source.py on PVE as /usr/local/sbin/homelab-source
   owned by root, mode 0700. Use a dedicated SSH key restricted in the PVE
   root authorized_keys file to the desktop IP and this exact command.
   Preserve other keys. Never grant the pull key an interactive shell.

       restrict,from="<desktop-ip>",command="/usr/local/sbin/homelab-source" ssh-ed25519 <public-key>

   Configure the WSL SSH alias pve-backup with User root, the current
   HostName, IdentitiesOnly yes and the dedicated IdentityFile. Verify its
   host fingerprint at the console. Test that an unrelated command fails.
   Remove the key to revoke. The helper rejects unknown requests.
3. Create ~/.config/homelab-backup with mode 0700. Put a single age public
   recipient in recipient. Keep its private key offline, separate from the
   encrypted copies. Verify recovery before relying on this recipient.
4. From the project root, run the following after significant changes.
   The firewall play targets only the SSH twin with static inventory.
   It requires the existing authorized become setup. Avoid debug logging.

```bash
(cd ansible && ansible-playbook -i inventory/hosts.yml playbooks/backup-network.yml)
python scripts/backup/export.py host
python scripts/backup/export.py switch < /private/path/to/switch-export
python scripts/backup/export.py ap < /private/path/to/ap-export
```

Use the appliance UI for the last two exports and protect the originals.
The helper accepts at most 32 MiB per input. It checks the firewall XML,
host tar structure and host age (36 hours), then atomically replaces the
latest ciphertext per device under ~/.local/share/homelab-backup/exports.
Switch and AP exports are opaque. Test them on compatible hardware before
counting them as verified. These files alone provide no version history.

Restore by decrypting the selected .age file with the offline identity
into private scratch space on a trusted machine. Use the native configuration
import or review host settings selectively. Do not extract the host archive
over a live node. Never commit exports, keys or recovery passwords.
