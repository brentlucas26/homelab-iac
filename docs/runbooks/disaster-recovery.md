# Same-machine Proxmox rebuild and recovery

**Planning only. Do not wipe the host.** Complete the gates below first.
Use the [backup inventory](../backup-inventory.md) and
[ADR-008](../adr/008-backup-and-disaster-recovery.md). The objective is a
repeatable clean build with a short outage for stateful services.

## Before booking downtime

- [ ] Resolve the SSD1 archive exposure and decide the fate of 125 and 126.
      Confirm coverage for every current guest, including stopped guests.
- [ ] Make a private disk map by serial, by-id, UUID, VG and mount. Record
      NIC MACs, bridge membership, VLANs, switch port 3 mode, local console
      access, storage IDs, ownership mappings, guest MACs and passthrough.
      Keep this map and the current [network plan](../network.md) offline.
- [ ] On the desktop, cache a verified compatible PVE installer, packages,
      templates, pinned Git revision, controller dependencies and any required
      provider binaries. Securely retain Terraform state if used. Test access
      to age keys, backup passwords and local admin credentials with the
      vault, guest DNS names, external tunnels and SSO unavailable.
- [ ] Restore a representative native archive under an unused ID on an isolated
      network. Check bind mounts and devices before starting it. Never attach
      production writable paths or start duplicate identities on the LAN.
- [ ] Rehearse a clean node in an isolated VM where supported. Prove local
      login, networking, storage, API bootstrap, guest provisioning, Ansible
      convergence and application imports. Validate secrets and state recovery.
      A VM rehearsal cannot prove physical NIC order, GPU or disk mappings.
- [ ] Establish a tested desktop-to-clean-node transfer path using local
      credentials. Verify repository integrity and actually retrieve a backup.
      Test how to reach the host if its IP or SSH key changes. Verify any new
      fingerprint at the physical console.
- [ ] Record a restore route for every guest. Either provision fresh and
      import application data or restore a native archive. Keep the fallback
      separate from Terraform until reconciled. Do not depend on guest
      discovery to create the initial host or obtain the first API credential.

## Refresh the evidence

On the trusted PVE console, inspect metadata locally. Keep raw output private.
Compare every configured guest ID to both job membership and latest completed
archive. A matching filename alone cannot establish a successful backup.

```bash
pveversion
pct list
qm list
pvesh get /cluster/backup
pvenode task list --typefilter vzdump --limit 5
systemctl status pve-host-backup.timer pve-host-backup.service
pvesm status
lsblk -o NAME,MODEL,SERIAL,SIZE,FSTYPE,UUID,MOUNTPOINTS
pvs
lvs
grep -HE '^(mp[0-9]+|lxc.mount.entry):' /etc/pve/lxc/*.conf
find /mnt/SSD1/backups -type f -printf '%TY-%Tm-%Td %TH:%TM %s %m %f\n'
```

For each former SSD1 consumer, repeat a permission check against an existing
archive using the same in-guest path. Expect no access. Check the container
is running and the host file exists first, so an execution failure cannot
count as a pass.

```bash
archive=$(find /mnt/SSD1/backups/dump -name 'vzdump-lxc-140-*.tar.zst' -print -quit)
if [ -n "$archive" ] && [ -f "$archive" ]; then
  for id in 107 108 109 116 117 122 128 130; do
    echo "CT $id"
    pct exec "$id" -- sh -c '
      if test -r "$1" || test -w "$1" || test -w /mnt/SSD1/backups/dump; then
        echo EXPOSED
      else
        echo DENIED
      fi' sh "$archive" || echo "UNVERIFIED"
  done
else
  echo "UNVERIFIED - select an existing archive"
fi
```

## Measure the maintenance window

Time the final write freeze, final copy and verification, clean installation,
API bootstrap, critical guest recovery and acceptance checks. Add contingency
based on the slowest rehearsal. Record separate times for essential service
return and the full fleet. At 1 Gbit/s, 125.21 GiB takes about 18 minutes
**per transfer** even before protocol, disk and restore costs. Pre-stage the
baseline while guests run. Prioritize the smallest critical exports and defer
bulk media work. Measure compressed archive churn before relying on deltas.

| Drill | Evidence to record | Measured |
|---|---|---|
| Desktop recovery without PVE services | Snapshot ID, key access, verified retrieval | Pending |
| Clean install through reachable PVE API | Revision, console, bridges and storage | Pending |
| Critical service restore | Login, database, attachment and save checks | Pending |
| Native fallback | Isolated guest restore and service health | Pending |
| Total outage budget | Approved window minus measured fallback and contingency gives the switch-to-fallback deadline | Pending |

## Cutover gates

1. Keep the t740, AP and switch running. Check internet, DNS, DHCP and
   local management from the desktop. Keep the desktop awake on wired
   power and networking. Preserve the working switch and VLAN configuration.
2. Pause incoming writes, scheduled jobs and game servers cleanly. Take
   consistent final database exports and backups for changed guests. Record
   timestamps, checksums, guest mappings and the final successful snapshot.
3. **Stop before reinstall** if any required independent copy cannot be
   retrieved, disk identity is ambiguous, the fallback is untested or the
   remaining time is insufficient. Resume the original guests and jobs.
4. After a go decision, shut down cleanly. Disconnect or protect all
   non-target drives where feasible. Independently confirm the intended
   system disk by serial. **Overwriting it ends the option to boot back
   into the old host.** Use the rehearsed installation procedure only.
5. Bring up console and management first. Reattach preserved storage by
   identity without initializing it. Check filesystems, ownership, bridge
   mappings and API access. Use the old host export as a reference. Avoid
   overwriting the new node's entire cluster configuration.
6. Restore local identity and vault services, dependencies and essential
   applications first. Validate locally before enabling tunnel routes and
   public forwards. Confirm VPN routing and fail-closed behavior before
   starting dependent download clients. Restore media and monitoring last.
7. If the deadline is reached, stop automated provisioning, check for partial
   resources and use the rehearsed native restore path. If the base node
   itself failed, recover a compatible working node first. Keep one writer
   per dataset. Preserve any new writes before reverting application data.
8. Check admin access, household connectivity, IoT isolation, application
   logins, game saves and media paths. Resume jobs, verify the next backup
   and test retrieval. Record actual outage and recovery points. Keep the
   pre-rebuild copies until recovery is accepted.

## Implementation and test sequence

1. [Isolate archives and seal infrastructure exports](backup-exports.md)
2. [Prepare desktop recovery storage](desktop-backup.md)
3. [Enable selected application exports](application-backups.md)
4. [Choose and enroll an optional off-site destination](offsite-backup.md)
5. [Verify restores and record downtime](restore-testing.md)
