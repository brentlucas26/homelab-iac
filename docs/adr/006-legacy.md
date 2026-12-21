# ADR-006 — Preserve guest addresses on temporary VLAN 60

## Status

Accepted

## Decision

Move the former Spectrum LAN to VLAN 60 on the t740. Keep gateway and DNS at
`192.168.1.1`, retain DHCP mappings by MAC and put switch port 3 in untagged
VLAN 60. This keeps Cloudflare origins, monitors and the OpenWRT WAN address
working while services migrate individually. The cost is a shared broadcast
domain whose members can still reach one another directly.

Use the staging subnet only when Spectrum is upstream. Never put WAN and
LEGACY on the same subnet. See the [runbook](../runbooks/LEGACY.md).

## Exit criteria

- Proxmox management is reachable on a unique MGMT address. Reserve the
  switch address separately. No guest or switch access port needs VLAN 60.
- Each migrated service has working DNS, monitoring, tunnel routes and any
  required public forwards. Tailscale no longer advertises the old subnet.
- OpenWRT is retired after verifying VPN egress and loss of connectivity
  when the tunnel drops. Check both IP families.
- No active or stopped guest needs a legacy lease. Confirm against inventory
  and observed traffic before removing rules, leases, pool, aliases and VLAN.
- Keep public WAN protection enabled independently of the migration flag.
  Remove obsolete objects explicitly, including VLAN 60 on the switch.
  Verify access and isolation and require a second run with zero changes.
