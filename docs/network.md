# Homelab Network Architecture

This document defines the physical port map, **TP-Link TL-SG108E** 802.1Q VLAN switch plan, inter-VLAN firewall matrix, public WAN, emergency anti-lockout plan, deterministic VMID-to-IP addressing rules, VPN egress policy, Unbound DNS architecture (`bloocus.us`), and OPNsense automation via `oxlorg.opnsense` (see [`ADR-004`](adr/004-opnsense-automation.md)).

---

## 1. VLAN Architecture

Except for temporary LEGACY, internal networks follow the `10.10.<VLAN_ID>.0/24` addressing pattern, where the third octet matches the VLAN tag.

| VLAN | Name | Subnet | Gateway | Members | Reaches / Access Policy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **10** | **MGMT** | `10.10.10.0/24` | `10.10.10.1` | Switch, AP and OPNsense management | Reachable **only** from HOME admin devices, and `igb2` emergency port |
| **20** | **SERVICES** | `10.10.20.0/24` | `10.10.20.1` | Migrated apps | Internet (`!RFC1918`); HOME can reach reverse proxy & published ports |
| **30** | **DMZ** | `10.10.30.0/24` | `10.10.30.1` | Game servers | Internet only (`!RFC1918`, `This Firewall` blocked); inbound game ports forwarded |
| **40** | **HOME** | `10.10.40.0/24` | `10.10.40.1` | PCs, phones, TVs | Internet (`!RFC1918`), SERVICES via reverse proxy, MGMT and LEGACY for admins, Plex for all HOME clients |
| **50** | **IOT** | `10.10.50.0/24` | `10.10.50.1` | Xbox, smart devices, guests | Internet and Plex on TCP 32400 (`!RFC1918`, `This Firewall` blocked); AP handles wireless client isolation |
| **60** | **LEGACY** | `192.168.1.0/24` | `192.168.1.1` | Proxmox `.151`, vmbr0 guests and OpenWRT WAN `.150` | Gateway DNS and non-private IPv4 destinations. HOME admins inbound, Plex TCP 32400 from HOME and IOT |

---

## 2. Router Port Map (HP t740 — OPNsense)

OPNsense runs bare-metal on an **HP t740 Thin Client** (see [`ADR-002`](adr/002-dedicated-router-hardware.md)) with a multi-port Intel `igb` NIC so no WAN traffic passes through the Proxmox hypervisor.

| Interface | Hardware Port | Role | Mode | Subnet / VLANs Carried | Connected To |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`igb0`** | NIC Port 0 | **LAN Trunk** | Hybrid Trunk | `10` (MGMT — Untagged/Native), `20` (SERVICES), `30` (DMZ), `40` (HOME), `50` (IOT), `60` (LEGACY) | TP-Link TL-SG108E (`Port 1`) |
| **`igb1`** | NIC Port 1 | Spare | Unassigned | — | Reserved |
| **`igb2`** | NIC Port 2 | **Emergency / Anti-Lockout** | Untagged Access | `10.10.99.0/24` (`10.10.99.1` gateway + DHCP) | Direct laptop Ethernet cable (only when needed) |
| **`igb3`** | NIC Port 3 | **WAN** | Untagged (DHCP) | Public IPv4 from Spectrum | ISP Modem / ONT |

---

## 3. Public WAN

The modem connects directly to `igb3`. OPNsense blocks private and bogon sources on WAN.
Spectrum no longer routes the LAN. See [WAN management](adr/007-wan-api.md) and the
[LEGACY runbook](runbooks/LEGACY.md) for Minecraft and Plex forwards, rollback and verification.
See the [t740 checks](runbooks/t740.md) for the desktop port and Xbox inbound UDP 3074 and outbound static-port NAT.

---

## 4. Current Switch Port Map (TP-Link TL-SG108E — 8-Port Easy Smart)

All VLANs terminate on the **TP-Link TL-SG108E** via the uplink on **Port 1**. Because the TL-SG108E Easy Smart firmware permanently binds its own web management UI to **VLAN 1**, `MGMT` (`10.10.10.0/24`) is carried **untagged** between OPNsense `igb0` and TL-SG108E `Port 1` (VLAN `1` on the switch), while VLANs 20, 30, 40, 50 and 60 are 802.1Q tagged.

| Switch Port | Connected Device | Port Mode | PVID (Untagged) | Tagged VLANs | Notes |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Port 1** | HP t740 (`igb0`) | Trunk | 1 | 20, 30, 40, 50, 60 | Native MGMT |
| **Port 2** | Desktop | Access | 40 | None | HOME untagged only |
| **Port 3** | Proxmox (`nic0`) | Access | 60 | None | LEGACY untagged only, vmbr0 has no guest tags |
| **Port 4** | Xbox | Access | 50 | None | IOT untagged only, DHCP reservation `ANSIBLE IoT XBOX` |
| **Port 5** | Wireless Access Point (AP) | **Trunk** | `1` (`MGMT` Native) | `40`, `50` | AP management untagged on `MGMT`; Main SSID -> `40`, IoT/Guest SSID -> `50` |
| **Port 6** | Unused | Access | 1 | None | Untagged MGMT |
| **Port 7** | Unused | Access | 1 | None | Untagged MGMT |
| **Port 8** | Spare / Lab Bench | Access | 50 | None | Untagged IOT |

### Switch & AP Isolation Notes
* **Switch Management IP:** Static IP `10.10.10.3/24` (Gateway `10.10.10.1`). Untagged VLAN 1 (MGMT) members are ports 1, 5, 6 and 7.
* **Wireless Client Isolation:** Intra-VLAN client isolation for `IOT` (`50`) is enforced directly on the **Wireless Access Point's IoT/Guest SSID** (Layer 2 wireless isolation), not on OPNsense, since Layer 2 traffic on the same VLAN never hits the router.

---

## 5. Inter-VLAN Firewall Matrix & Rule Order

OPNsense enforces a **default-deny** policy on every interface. Rules are evaluated top-down on each VLAN interface:

### Rule Evaluation Order (Applied to `SERVICES`, `DMZ`, and `IOT`)
1. **Allow DNS:** Pass `TCP/UDP` port `53` from `<VLAN> net` to `This Firewall` (`10.10.X.1`).
2. **Block Router Management (`This Firewall`):** Block `any` from `<VLAN> net` to `This Firewall` *(prevents `SERVICES`, `DMZ`, and `IOT` from reaching the OPNsense web UI, SSH, or Unbound control ports on any gateway or WAN IP)*.
3. **Allow Internet Only (`!RFC1918`):** Pass `any` from `<VLAN> net` to `!RFC1918` *(an OPNsense alias containing `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`)*.

During the [LEGACY migration](runbooks/LEGACY.md), rule 95 on HOME and IOT allows TCP 32400 to `PLEX_HOST` before the common rules above. This includes guests on the IoT SSID.

### Access Matrix

This matrix describes the target networks after [LEGACY retirement](adr/006-legacy.md).
Today HOME rule 85 also allows `HOME_ADMIN_HOSTS` to LEGACY, and the TCP forwards terminate on CTs 123 and 116. WAN UDP 3074 forwards to the Xbox reservation on IOT.

| Source \ Destination | **This Firewall (OPNsense UI/SSH)** | **10 (MGMT)** | **20 (SERVICES)** | **30 (DMZ)** | **40 (HOME)** | **50 (IOT)** | **!RFC1918 (Internet)** |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **10 (MGMT)** | **Allow** | **Allow** | **Allow** (Admin/Ansible/Tailscale) | **Allow** (Admin/Ansible/Tailscale) | **Allow** *(Tailscale `10.10.10.140` only)* | **Block** | **Allow** *(Tailscale & updates)* |
| **20 (SERVICES)** | **Block** *(DNS `53` only)* | **Block** | **Allow** | **Block** | **Block** | **Block** | **Allow** *(qBittorrent via WG)* |
| **30 (DMZ)** | **Block** *(DNS `53` only)* | **Block** | **Block** | **Allow** | **Block** | **Block** | **Allow** (Internet only) |
| **40 (HOME)** | **Allow** *(Admin PC only)* | **Allow** *(Admin PC only)* | **Allow** *(Reverse Proxy & published ports)* | **Allow** *(Game ports)* | **Allow** | **Allow** *(Optional)* | **Allow** |
| **50 (IOT)** | **Block** *(DNS `53` only)* | **Block** | **Block** | **Block** | **Block** | **AP L2 Isolation** | **Allow** |
| **99 (Emergency `igb2`)** | **Allow** (Unconditional) | **Allow** | **Allow** | **Allow** | **Allow** | **Allow** | **Block** |
| **WAN (Inbound)** | **Block** | **Block** | **Block** | **Allow** *(Game ports)* | **Block** | Xbox UDP 3074 only | — |

Current Tailscale runs on CT 137 at `192.168.1.14`. The following placement is planned.

### Target Tailscale Placement & Availability (`VMID 140` -> `10.10.10.140`)
* **Placement:** Tailscale runs as an LXC guest on Proxmox at **VMID `140`** (`10.10.10.140` in `MGMT`), matching the deterministic VMID formula (`1XX -> MGMT`).
* **Access:** `MGMT` already permits outbound `!RFC1918` (for WireGuard peer connections) and inbound management to `MGMT`, `SERVICES`, and `DMZ`, with a host-specific rule allowing `10.10.10.140` -> `HOME` (`40`).
* **Availability:** Because VMID `140` runs on Proxmox, **Tailscale does not survive Proxmox downtime**. Physical access from `HOME` or the dedicated `igb2` emergency port is used when Proxmox is offline.

---

## 6. Emergency Anti-Lockout & Recovery Plan

If a misconfigured firewall rule, VLAN tag change, or `oxlorg.opnsense` automation run locks out `MGMT` (`10.10.10.1`) and `HOME` (`10.10.40.1`):

1. **Primary Recovery — Dedicated Emergency Port (`igb2`):**
   * `igb2` is configured as an independent untagged interface (`10.10.99.1/24`) with its own DHCP server (`10.10.99.10`–`10.10.99.20`) and a permanent top-level firewall rule allowing `10.10.99.0/24` to `This Firewall` (`80`/`443`/`22`) and `MGMT`.
   * Plug an Ethernet cable directly from a laptop into **`igb2`** on the HP t740 and browse to `10.10.99.1` (HTTPS) to revert the rule or restore a config backup.
2. **Secondary Recovery — Local Console & Config Rollback:**
   * Connect a monitor and USB keyboard directly to the HP t740 console.
   * Use OPNsense console menu option **`13) Restore a backup`** to roll back to the previous automatic XML configuration revision, or option **`8) Shell`** (`pfctl -d` to temporarily disable packet filtering while fixing the rule in the web UI).

---

## 7. DNS Architecture (`bloocus.us`)

All VLANs use **OPNsense Unbound** directly as their sole DNS resolver—eliminating AdGuard Home as a separate container so DNS never depends on Proxmox uptime and no cross-VLAN DNS firewall holes are needed.

* **DHCP DNS Server (All VLANs):** DHCP hands out the **OPNsense VLAN gateway (`10.10.X.1`)** on every VLAN (`10`, `20`, `30`, `40`, `50`).
* **Ad & Tracker Blocking (Unbound DNSBL):** Enabled natively in OPNsense (**Services -> Unbound DNS -> Blocklist**) using curated blocklists (e.g., OISD / StevenBlack) without requiring a separate AdGuard container.
* **Split-Horizon Overrides:** Unbound Host Overrides resolve `*.bloocus.us` directly to the internal reverse proxy IP on `SERVICES`, keeping internal traffic local without hairpin NAT.

### Plex local connections

Plex clients use hostnames under `plex.direct` to connect securely to the
local server. DNS rebinding protection in OPNsense Unbound blocked answers
containing the server's private IP address (`192.168.1.111`). Clients could
lose the local connection even when the firewall allowed TCP 32400.

The OPNsense role includes `plex.direct` in `opnsense_unbound_private_domains`
under **Services > Unbound DNS > Advanced > Private Domains**. This allows
private addresses for Plex while keeping rebinding protection enabled for
other domains. See the [local playback checks](runbooks/LEGACY.md#plex-and-isolation-checks).

### Domain Conventions

| Pattern | Scope | Target | Example |
| :--- | :--- | :--- | :--- |
| `<service>.bloocus.us` | Internal (Split-Horizon) | Internal Reverse Proxy (`SERVICES`) | `plex.bloocus.us`, `seerr.bloocus.us`, `homepage.bloocus.us` |
| `<game>.bloocus.us` | External & Internal | OPNsense WAN (port-forwarded to `DMZ`) | `mc.bloocus.us`, `amp.bloocus.us` |
| `<host>.mgmt.bloocus.us` | Management Only | Direct `MGMT` (`10.10.10.0/24`) IP | `pve.mgmt.bloocus.us`, `opnsense.mgmt.bloocus.us`, `pbs.mgmt.bloocus.us` |

---

## 8. Deterministic VMID-to-IP Mapping

After leaving LEGACY, guest IPs follow their Proxmox **VMID** so an address is never a lookup:

* **First digit -> VLAN:** `1` = MGMT (`10`), `2` = SERVICES (`20`), `3` = DMZ (`30`)
* **Last two digits -> Host octet:** `100 + <last two digits>`

### Formula

    VLAN_OCTET = first_digit * 10
    HOST_OCTET = 100 + (VMID % 100)
    IP_ADDRESS = 10.10.<VLAN_OCTET>.<HOST_OCTET>

### Examples

| Guest Type | VMID | VLAN Digit | Last Two Digits | Resulting IP |
| :--- | :--- | :--- | :--- | :--- |
| **CT** | `140` | `1` -> `10` (MGMT) | `40` -> `100 + 40` | `10.10.10.140` *(Tailscale)* |
| **CT** | `210` | `2` -> `20` (SERVICES) | `10` -> `100 + 10` | `10.10.20.110` |
| **VM** | `301` | `3` -> `30` (DMZ) | `01` -> `100 + 1` | `10.10.30.101` |

### Reserved Host Ranges (Per Subnet)

| Host Octet Range | Allocation | Notes |
| :--- | :--- | :--- |
| `.1` | Default Gateway | OPNsense VLAN interface |
| `.2 – .19` | Core Infrastructure | Switch (`10.10.10.3`), Proxmox host, PBS, reverse proxy |
| `.20 – .99` | Reserved / Static Hosts | Non-VMID static assignments |
| `.100 – .199` | Proxmox Guests | Deterministic VMID mapping (`X00`–`X99` -> `.100`–`.199`) |
| `.200 – .249` | DHCP Pool | Dnsmasq dynamic client leases (`LAN` and VLANs `20`–`50`) |

---

## 9. VPN Egress Policy

* **Scoped Routing:** After retirement of the OpenWRT gateway, only **qBittorrent** traffic leaves through the WireGuard VPN; all other guests and VLANs route normally over WAN.
* **Implementation & Kill Switch:** Enforced via a **Gluetun sidecar** or **OPNsense policy routing** with a strict kill switch so qBittorrent cannot fall back to clearnet WAN if the WireGuard tunnel drops.

---

## 10. OPNsense Configuration Management (`oxlorg.opnsense`)

OPNsense VLANs, interfaces, Dnsmasq DHCP pools, firewall aliases, firewall rules, NAT port forwards, and Unbound host overrides are managed declaratively via Ansible using the **`oxlorg.opnsense`** collection (declared in `ansible/requirements.yml`; see [`ADR-004`](adr/004-opnsense-automation.md) and [`ADR-005`](adr/005-dnsmasq-dhcp-server.md)):

* **API Authentication:** Uses per-host OPNsense API credentials stored in `secrets/opnsense.sops.yml` and loaded on demand via `community.sops.load_vars` (`no_log: true`).
* **Backup Strategy:** Day-to-day configuration changes live in Git via `oxlorg.opnsense` for clean YAML diffs; periodic encrypted `config.xml` snapshots are stored off-repo (Vaultwarden / secured USB) solely for cold-metal recovery.
* **Safety Guardrails:**
  * Emergency interface **`igb2` (`10.10.99.0/24`)** rules are excluded from automated deletion/purging so Ansible runs cannot sever recovery access.
  * Changes are validated with `--check --diff` before applying against `opnsense.mgmt.bloocus.us`.
