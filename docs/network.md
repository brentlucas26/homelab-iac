# Homelab Network Architecture

This document defines the VLAN segmentation, deterministic VMID-to-IP addressing rules, VPN egress policy, and DNS setup under `bloocus.us`.

---

## 1. VLAN Architecture (`10.10.X.0/24`)

All internal networks follow the `10.10.<VLAN_ID>.0/24` addressing pattern, where the third octet matches the VLAN tag.

| VLAN | Name | Subnet | Gateway | Members | Reaches / Access Policy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **10** | **MGMT** | `10.10.10.0/24` | `10.10.10.1` | Proxmox host, switch, OPNsense UI, PBS | Reachable **only** from HOME admin PC and Tailscale |
| **20** | **SERVICES** | `10.10.20.0/24` | `10.10.20.1` | All app guests | Internet; HOME can reach published ports |
| **30** | **DMZ** | `10.10.30.0/24` | `10.10.30.1` | Game servers | Internet only; inbound game ports forwarded |
| **40** | **HOME** | `10.10.40.0/24` | `10.10.40.1` | PCs, phones, TVs, Xbox | Internet, SERVICES via reverse proxy |
| **50** | **IOT** | `10.10.50.0/24` | `10.10.50.1` | Smart devices, guests | Internet only |

---

## 2. Deterministic VMID-to-IP Mapping

Guest IPs follow their Proxmox **VMID** so an address is never a lookup:

* **First digit → VLAN:** `1` = MGMT (`10`), `2` = SERVICES (`20`), `3` = DMZ (`30`)
* **Last two digits → Host octet:** `100 + <last two digits>`

### Formula
```text
VLAN_OCTET = first_digit * 10
HOST_OCTET = 100 + (VMID % 100)
IP_ADDRESS = 10.10.<VLAN_OCTET>.<HOST_OCTET>
```

### Examples

| Guest Type | VMID | VLAN Digit | Last Two Digits | Resulting IP |
| :--- | :--- | :--- | :--- | :--- |
| **CT** | `101` | `1` $\rightarrow$ `10` (MGMT) | `01` $\rightarrow$ `100 + 1` | `10.10.10.101` |
| **CT** | `210` | `2` $\rightarrow$ `20` (SERVICES) | `10` $\rightarrow$ `100 + 10` | `10.10.20.110` |
| **VM** | `301` | `3` $\rightarrow$ `30` (DMZ) | `01` $\rightarrow$ `100 + 1` | `10.10.30.101` |

### Reserved Host Ranges (Per Subnet)

| Host Octet Range | Allocation | Notes |
| :--- | :--- | :--- |
| `.1` | Default Gateway | OPNsense VLAN interface |
| `.2 – .19` | Core Infrastructure | Hypervisor, switch, PBS, reverse proxy, DNS |
| `.20 – .99` | DHCP Pool | Dynamic client leases (HOME / IOT) |
| `.100 – .199` | Proxmox Guests | Deterministic VMID mapping (`X00`–`X99` $\rightarrow$ `.100`–`.199`) |

---

## 3. VPN Egress Policy

* **Scoped Routing:** Only **qBittorrent** traffic leaves through the WireGuard VPN; all other guests and VLANs route normally over WAN.
* **Implementation & Kill Switch:** Enforced via a **Gluetun sidecar** or **OPNsense policy routing** with a strict kill switch so qBittorrent cannot fall back to clearnet WAN if the WireGuard tunnel drops.

---

## 4. DNS Architecture (`bloocus.us`)

* **Resolvers:** **AdGuard Home** paired with **OPNsense's Unbound** recursive resolver serves DNS across every VLAN (`10`, `20`, `30`, `40`, `50`).
* **Split-Horizon Override:** A local DNS rewrite/override resolves `*.bloocus.us` directly to the internal reverse proxy IP when on the home network, keeping internal service traffic local without hairpin NAT.

### Domain Conventions

| Pattern | Scope | Target | Example |
| :--- | :--- | :--- | :--- |
| `<service>.bloocus.us` | Internal (Split-Horizon) | Internal Reverse Proxy (`SERVICES`) | `plex.bloocus.us`, `seerr.bloocus.us`, `homepage.bloocus.us` |
| `<game>.bloocus.us` | External & Internal | OPNsense WAN (port-forwarded to `DMZ`) | `mc.bloocus.us`, `amp.bloocus.us` |
| `<host>.mgmt.bloocus.us` | Management Only | Direct `MGMT` (`10.10.10.0/24`) IP | `pve.mgmt.bloocus.us`, `opnsense.mgmt.bloocus.us`, `pbs.mgmt.bloocus.us` |
