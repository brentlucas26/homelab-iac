# ADR-008 — Recover Proxmox on the same hardware

## Status

Proposed. The [coverage audit](../backup-inventory.md) is complete for local
guest archives. Independent copies and recovery drills are still pending.

## Context

The next server will reuse the current machine. Once installation overwrites
the system disk, the old host cannot run alongside its replacement. The t740
provides routing, DNS and DHCP independently, so a server outage should leave
the household network operational. There is no budget for another storage
system. The desktop shuts down overnight and the laptop is out of scope.

## Decision

Keep nightly local backups for short recoveries. Have the desktop pull
completed backups into an encrypted, versioned Restic repository on
`D:\Homelab-Backups` during the day, with a **500 GB initial budget**.
Only the desktop needs repository write access. Keep a separate encrypted
off-site set of small, critical exports within a free quota. Choose a provider
after measuring the exports. No paid overflow is assumed.

Prepare two recovery paths before reinstalling.

1. **Planned rebuild.** Test the base install, network and storage definitions
   in isolation. Once the node API works, use Terraform for new guest
   resources and Ansible for host and guest configuration. Restore application
   state separately. Pin the tested code revision and keep state, credentials
   and install media available without the node.
2. **Fallback.** Keep known-working native guest archives and the previous
   host configuration accessible from the desktop. If automation stalls,
   restore essential guests on a compatible clean installation using their
   original network identities. Reconcile or import them before a subsequent
   Terraform apply. Never let two tools create the same guest.

Keep the [LEGACY compatibility network](006-legacy.md) while guests depend
on it. Schedule renumbering, storage redesign and firewall upgrades separately
from the reinstall. Use the layout actually in service at cutover.

## Consequences

- Host failure can interrupt applications until the desktop is available.
  Missed daytime pulls increase potential data loss. Two computers in one
  house still share site risk.
- Keep replaceable media in place and accept its loss until separate storage
  is affordable. Identify personal recordings and other exceptions explicitly.
- Recovery depends on independent keys and measured restore times. A green
  backup job alone cannot authorize a reinstall.
- Revisit dedicated backup hardware if the measured working set outgrows
  the desktop budget or missed pulls exceed the agreed recovery objectives.

The [rebuild runbook](../runbooks/disaster-recovery.md) defines the go/no-go
checks and the boundary after which recovery requires a restore.
