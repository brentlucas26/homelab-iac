# Backup coverage before the Proxmox rebuild

**2026-12-23, 02:34–02:36 EST · homelab · Proxmox VE 9.3.1**

Read-only observations from job definitions, task history, guest configs,
filesystem metadata and access checks. No archive contents were inspected
or restored. The host is **not ready for a destructive rebuild**.

## Local coverage

| Source | Evidence | Gap |
|---|---|---|
| 28 running LXCs | Explicit 02:00 daily list, snapshot + zstd, keep last 3. Three archives each, newest Dec 23. | Explicit lists omit new guests unless updated. |
| AMP 100, stopped | Sunday 03:00, snapshot + zstd, storage default keep last 3. Three archives, newest Dec 20. | AMP and its backups share the WD drive. Take a fresh copy if saves change. |
| Prometheus 125 and Grafana 126, stopped | Both still have local-lvm disks. Neither scheduled nor archived on SSD1. | Export wanted dashboards, provisioning and data or explicitly approve retirement before wiping. Keep both stopped pending review. |
| Host | 02:45 `pve-host-backup.timer`, last service result success. Fourteen rolling tarballs through Dec 22 plus one older June archive, ~3 GiB total. | Verify contents on restore. Keep sensitive host material encrypted off-host. |
| Older IDs 102, 103, 104, 113, 124, 131 | 12 archives without a matching current guest, including a QEMU archive. | Identify ownership before retention changes. No deletion proposed. |

The last five vzdump jobs reported OK. **29 of 31 current guests** have
archives. No current QEMU guests were listed. Use the live cluster inventory
including stopped guests, since the dynamic inventory only selects running
containers. The older [service inventory](inventory.md) is historical.

The host script references network, storage and guest definitions under
`/etc/network`, `/etc/fstab` and `/etc/pve`, plus SSH material, boot settings,
cron, systemd units and local scripts. Treat the entire export as sensitive.

## Disk boundaries and capacity

| Physical device | Current use | Recovery implication |
|---|---|---|
| Samsung 980 1 TB | EFI, PVE root, local-lvm | Reinstall can destroy guest disks and host configuration together. |
| WD Blue SN580 1 TB | AMP-Storage on partition 1, SSD1 on partition 2 | Preserve both partitions. SSD1 hosts archives, downloads and FLEX media. ~253 GiB available. |
| WD 1 TB / Seagate 2 TB / Toshiba 14 TB | HDD1 / HDD2 / HDD3 | Preserve by filesystem identity. No independent media copy. |

The NVMe device order **reversed** since the Dec 18 inventory. Record model,
serial, by-id path, filesystem UUID and LVM mapping privately before selecting
any install target. Never choose a disk by its Linux enumeration alone.

| Measured compressed guest archives | GiB |
|---|---:|
| Newest archive per covered current guest | 125.21 |
| Of which Crafty 123 / AMP 100 / Plex 116 | 50.46 / 41.89 / 11.71 |
| All 99 retained guest archives including historical IDs | 419.24 |

Desktop D: had ~1.55 TiB free at audit. A 500 GB budget is ~466 GiB.
Start with one verified current set and critical exports. Two similarly
sized sets would use ~250 GiB before staging, indexes or other data. Copying
all history first would leave only ~46 GiB before host backups. Measure
actual repository growth and peak staging space before expanding retention.
Do not assume high deduplication of compressed archives.

## Mount and application audit

**Priority finding.** Eight running unprivileged containers have read-write
SSD1 mounts. The dump directory is 0755 and all 99 guest archives are 0644.
Inside each container, root passed a read permission check on the latest
Vaultwarden archive. Write checks on that file and dump directory failed.
The host backup directory was inaccessible. These checks show exposure,
not evidence of anyone reading the data.

| Consumers | Host bind mounts |
|---|---|
| Sonarr 107, Radarr 108, Prowlarr 109, Plex 116, Tdarr 117, qBittorrent 122 | SSD1 and HDD1–3 |
| Unpackerr 128 | SSD1 |
| Sportarr 130 | SSD1 and HDD3 |

Narrow each mount to required application paths or isolate backup storage
outside every guest-visible tree. Repeat negative read/write checks for
all eight and verify the next backup and media workflows. A read-only
parent mount would still expose archives.

Host bind-mount contents require separate protection. See the
[Proxmox administration guide](https://pve.proxmox.com/pve-docs/pve-admin-guide.pdf).
Review special devices such as GPU and tunnel mappings before restores.

| Priority | Observed data or dependency | Required recovery copy |
|---|---|---|
| Critical | Vaultwarden 140, SQLite and attachments in `/var/lib/vaultwarden` | Consistent database export, attachments, keys and configuration. [Backup guidance](https://github.com/dani-garcia/vaultwarden/wiki/Backing-up-your-vault). |
| Critical | Authentik 120, PostgreSQL directory plus managed volume at `/opt/authentik-data` with `backup=1` | Database dump, secret material and persistent files. Test login after restore. |
| Critical | Crafty 123 under `/opt/crafty-controller` and AMP 100 | Confirm active world/save paths, flush writes and export saves separately. Archive size includes other files. |
| Critical | t740, switch, AP, host, OpenWRT 106, tunnel 119, controller repo and recovery keys | Current encrypted exports, tested access independent of Vaultwarden and separate offline key recovery. Confirm appliance export availability. |
| Important | Plex 116 under `/var/lib/plexmediaserver`, automation apps, monitoring and remaining guests | Guest archives plus configuration and any persistent bind-mounted exceptions. |
| Replaceable | Movies, TV, downloads and caches | Excluded by agreement. Identify unique recordings before exclusion. |

## Proposed retention and recovery targets

Current local retention stays unchanged. No desktop or cloud job was created
by this audit. RPO is acceptable data loss. RTO is time to restored service
with working hardware available. These are targets pending drills.

| Scope | Proposed retention | Target RPO / RTO |
|---|---|---|
| Network devices | After changes, last 10 encrypted exports | Last approved change / 1 h |
| PVE host | 14 local daily, 8 weekly off-host | 24 h / 4 h |
| Vaultwarden and active game saves | 6-hour exports, 14 daily and 8 weekly recovery points | 6 h locally / 2 h vault, 4 h games |
| Authentik | Daily exports, 14 daily and 8 weekly | 24 h / 2 h |
| Other guests | 3 local archives, start with 1 desktop set, expand after measuring | 24 h for daily guests / 8 h Plex, 24 h others |
| Stopped AMP | Weekly while inactive, fresh export before changes | Last saved state / 4 h |

Run desktop pulls after login and retry during the day. Alert after 36 h
without success. Host-loss RPO is the age of the last independent copy.
A six-hour host-loss target requires an additional always-on export path.
Prioritize small critical exports off-site within measured free space.
See [ADR-008](adr/008-backup-and-disaster-recovery.md) and the
[rebuild checklist](runbooks/disaster-recovery.md).
