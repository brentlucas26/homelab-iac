# ADR-002: Dedicated Router Hardware (HP t740) vs. Virtualized Router VM

* **Status:** Accepted
* **Date:** 2026-11-30
* **Deciders:** Homelab Maintainer
* **Scope:** Network Edge, Routing, Firewall, and DNS (`OPNsense`)

---

## Context

The homelab relies on OPNsense to handle WAN routing, 5-VLAN segmentation (`10.10.X.0/24`), inter-VLAN firewalling, Unbound recursive DNS, and selective WireGuard egress for qBittorrent. We needed to decide whether to virtualize OPNsense as a VM on the Proxmox VE hypervisor or run it on dedicated physical hardware—specifically an **HP t740 Thin Client** equipped with a multi-port Intel `igb` NIC.

Virtualizing the router consolidates hardware into one box, whereas running it bare-metal on a dedicated mini PC separates network infrastructure from compute workloads.

---

## Decision

We will run OPNsense bare-metal on a dedicated **HP t740 Thin Client** rather than as a virtual machine on Proxmox VE.

### Core Reasoning
1. **Network survives Proxmox downtime and maintenance:** Rebooting the Proxmox host, upgrading kernel/ZFS packages, or troubleshooting hypervisor issues never drops internet access, DHCP, Unbound DNS, or local VLAN routing for the rest of the household (`HOME` and `IOT`).
2. **Zero WAN traffic touches the hypervisor:** Untrusted WAN packets terminate directly on the dedicated HP t740 firewall appliance rather than traversing Proxmox virtual bridges (`vmbr`), PCIe passthrough layers, or host kernel networking—reducing the hypervisor's attack surface and eliminating PCIe passthrough complexity during host recovery.

---

## Alternatives Considered

| Option | Pros | Cons | Why Rejected |
| :--- | :--- | :--- | :--- |
| **OPNsense VM on Proxmox VE** | Saves physical space and power; easy VM snapshots before upgrades. | Taking Proxmox offline kills internet and DNS for the entire house; requires PCIe NIC passthrough or exposing WAN to a virtual bridge; creates a chicken-and-egg recovery loop if Proxmox fails to boot. | Hypervisor maintenance should never cause a household network outage, and WAN traffic should not traverse the hypervisor. |
| **Consumer All-in-One Router** | Simple setup out of the box. | Lacks proper 802.1Q VLAN tagging, granular inter-VLAN firewall matrices, Unbound split-horizon overrides, and policy-based WireGuard kill-switch routing. | Cannot enforce our 5-VLAN isolation or qBittorrent VPN policy. |
| **Encrypted config.xml Backup** | Fastest; Importing config.xml on a fresh OPNsense install restores all settings. | Restoring config.xml overwrites the entire router state & usually requires a firewall reload or reboot; Any changes in OPNsense's web UI requires a re-export, re-encrypt, and re-commit of config.xml. | Relying solely on an encrypted config.xml gives up code reviewability, drift prevention, and cross-tool variable sharing. |

---

## Consequences

### Positive
* **High household availability:** Proxmox maintenance windows can happen anytime without disrupting PCs, TVs, or smart devices.
* **Clean security boundary:** Physical separation between the WAN edge firewall (`t740`) and internal compute workloads (`homelab` Proxmox node).
* **Predictable troubleshooting:** Clear physical port mapping (`igb0` LAN trunk, `igb2` emergency port, `igb3` WAN) makes packet captures and physical link checks straightforward.

### Negative & Trade-offs
* **Extra physical device:** Adds one low-power mini PC (`HP t740`) and its power supply to the rack/shelf.
* **Separate backup workflow:** OPNsense XML configuration backups must be exported/backed up independently of Proxmox Backup Server (PBS) VM snapshots.
