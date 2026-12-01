# Homelab Network Architecture

This document defines the physical port map, **TP-Link TL-SG108E** 802.1Q VLAN switch plan, inter-VLAN firewall matrix, deterministic VMID-to-IP addressing rules, VPN egress policy, and DNS setup under `bloocus.us`.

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

## 2. Router Port Map (HP t740 — OPNsense)

OPNsense runs bare-metal on an **HP t740 Thin Client** (see [`ADR-002`](adr/002-dedicated-router-hardware.md)) with a multi-port Intel `igb` NIC so no WAN traffic passes through the Proxmox hypervisor.

| Interface | Hardware Port | Role | Mode | VLANs Carried | Connected To |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`igb0`** | NIC Port 0 | **WAN** | Untagged (DHCP / ISP) | None (Untagged WAN) | ISP Modem / ONT |
| **`igb1`** | NIC Port 1 | **LAN Trunk** | Hybrid Trunk | `10` (MGMT — Untagged/Native), `20` (SERVICES), `30` (DMZ), `40` (HOME), `50` (IOT) | TP-Link TL-SG108E (`Port 1`) |
| **`igb2` / `igb3`** | NIC Ports 2–3 | Spare / Emergency | Unassigned | — | Reserved for direct emergency MGMT access or LAGG |

---

## 3. Switch Port Plan (TP-Link TL-SG108E — 8-Port Easy Smart)

All VLANs terminate on the **TP-Link TL-SG108E** via the uplink on **Port 1**. Because the TL-SG108E Easy Smart firmware permanently binds its own web management UI to **VLAN 1** (there is no option to change the switch's management VLAN), `MGMT` (`10.10.10.0/24`) is carried **untagged** between OPNsense `igb1` and TL-SG108E `Port 1` (VLAN `1` on the switch), while `20`–`50` are 802.1Q tagged.

| Switch Port | Connected Device | Port Mode | PVID (Untagged) | Tagged VLANs | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Port 1** | HP t740 (`igb1`) | **Trunk** | `1` (`MGMT` Native) | `20`, `30`, `40`, `50` | Router uplink: `MGMT` (`10.10.10.0/24`) untagged + VLANs `20`–`50` tagged |
| **Port 2** | Proxmox VE Host (`homelab`) | **Trunk** | `1` (`MGMT` Native) | `20`, `30` | Host `vmbr0` management untagged on `MGMT`; bridges guests onto VLANs `20` & `30` |
| **Port 3** | Proxmox Backup Server (`PBS`) | **Access** | `1` (`MGMT` Native) | None | Isolated to `MGMT` (`10.10.10.0/24`) only |
| **Port 4** | Admin Workstation / PC | **Access** | `40` | None | Untagged VLAN `40` (HOME); permitted to reach `MGMT` (`10.10.10.0/24`) via firewall |
| **Port 5** | Wireless Access Point (AP) | **Trunk** | `1` (`MGMT` Native) | `40`, `50` | AP management untagged on `MGMT`; Main SSID → `40`, IoT/Guest SSID → `50` |
| **Port 6** | Living Room / TV / Xbox | **Access** | `40` | None | Untagged VLAN `40` (HOME) |
| **Port 7** | Smart Home Hub / IoT Bridge | **Access** | `50` | None | Untagged VLAN `50` (IOT) |
| **Port 8** | Spare / Lab Bench | **Access** | `40` | None | Untagged VLAN `40` (HOME) safe default |

### TL-SG108E Configuration Notes
* **Switch Management IP:** Set static IP `10.10.10.2/24` (Gateway `10.10.10.1`) on the TL-SG108E. Because only Ports `1`, `2`, `3`, and `5` are members of untagged VLAN `1` (`MGMT`), no `HOME` (`40`) or `IOT` (`50`) client port can reach the switch UI without passing through OPNsense firewall rules.
* **No Double-Tagging:** Each port carries a VLAN either **untagged (PVID)** or **tagged**, never both on the same port.

---

## 4. Inter-VLAN Firewall Matrix

OPNsense enforces a **default-deny** policy between VLANs. Stateful inspection allows return traffic for permitted flows, while new connections are governed by the matrix below:

| Source ↓ \ Destination → | **10 (MGMT)** | **20 (SERVICES)** | **30 (DMZ)** | **40 (HOME)** | **50 (IOT)** | **WAN (Internet)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **10 (MGMT)** | **Allow** (Intra-VLAN) | **Allow** (Admin/Ansible) | **Allow** (Admin/Ansible) | **Block** | **Block** | **Allow** (Updates/NTP) |
| **20 (SERVICES)** | **Block** | **Allow** (Intra-VLAN) | **Block** | **Block** | **Block** | **Allow** *(qBittorrent via WG only)* |
| **30 (DMZ)** | **Block** | **Block** | **Allow** (Intra-VLAN) | **Block** | **Block** | **Allow** (Internet only) |
| **40 (HOME)** | **Allow** *(Admin PC & Tailscale only)* | **Allow** *(Reverse Proxy & published ports)* | **Allow** *(Game ports)* | **Allow** (Intra-VLAN) | **Allow** *(Optional: manage IoT)* | **Allow** (Internet) |
| **50 (IOT)** | **Block** | **Block** | **Block** | **Block** | **Block** *(Client isolation)* | **Allow** (Internet only) |
| **WAN (Inbound)** | **Block** | **Block** | **Allow** *(Forwarded game ports only)* | **Block** | **Block** | — |

### Key Firewall Notes
* **DNS & NTP Exception (All VLANs):** Every VLAN (`10`, `20`, `30`, `40`, `50`) is allowed UDP/TCP port `53` to its respective OPNsense gateway (`10.10.X.1`) for AdGuard Home + Unbound DNS resolution, while external DNS (`!10.10.X.1:53`) is blocked or redirected.
* **MGMT Protection:** Only the static IP of the **HOME Admin PC** (`10.10.40.X`) and authenticated **Tailscale** clients can initiate connections to `10.10.10.0/24` (Proxmox UI/SSH, OPNsense UI, TL-SG108E switch UI, PBS).

---

## 5. Deterministic VMID-to-IP Mapping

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
| **CT** | `101` | `1` → `10` (MGMT) | `01` → `100 + 1` | `10.10.10.101` |
| **CT** | `210` | `2` → `20` (SERVICES) | `10` → `100 + 10` | `10.10.20.110` |
| **VM** | `301` | `3` → `30` (DMZ) | `01` → `100 + 1` | `10.10.30.101` |

### Reserved Host Ranges (Per Subnet)

| Host Octet Range | Allocation | Notes |
| :--- | :--- | :--- |
| `.1` | Default Gateway | OPNsense VLAN interface |
| `.2 – .19` | Core Infrastructure | Switch (`10.10.10.2`), Proxmox host, PBS, reverse proxy, DNS |
| `.20 – .99` | DHCP Pool | Dynamic client leases (HOME / IOT) |
| `.100 – .199` | Proxmox Guests | Deterministic VMID mapping (`X00`–`X99` → `.100`–`.199`) |

---

## 6. VPN Egress Policy

* **Scoped Routing:** Only **qBittorrent** traffic leaves through the WireGuard VPN; all other guests and VLANs route normally over WAN.
* **Implementation & Kill Switch:** Enforced via a **Gluetun sidecar** or **OPNsense policy routing** with a strict kill switch so qBittorrent cannot fall back to clearnet WAN if the WireGuard tunnel drops.

---

## 7. DNS Architecture (`bloocus.us`)

* **Resolvers:** **AdGuard Home** paired with **OPNsense's Unbound** recursive resolver serves DNS across every VLAN (`10`, `20`, `30`, `40`, `50`).
* **Split-Horizon Override:** A local DNS rewrite/override resolves `*.bloocus.us` directly to the internal reverse proxy IP when on the home network, keeping internal service traffic local without hairpin NAT.

### Domain Conventions

| Pattern | Scope | Target | Example |
| :--- | :--- | :--- | :--- |
| `<service>.bloocus.us` | Internal (Split-Horizon) | Internal Reverse Proxy (`SERVICES`) | `plex.bloocus.us`, `seerr.bloocus.us`, `homepage.bloocus.us` |
| `<game>.bloocus.us` | External & Internal | OPNsense WAN (port-forwarded to `DMZ`) | `mc.bloocus.us`, `amp.bloocus.us` |
| `<host>.mgmt.bloocus.us` | Management Only | Direct `MGMT` (`10.10.10.0/24`) IP | `pve.mgmt.bloocus.us`, `opnsense.mgmt.bloocus.us`, `pbs.mgmt.bloocus.us` |
