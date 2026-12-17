# ADR-005: Dnsmasq for DHCPv4 with Unbound on Port 53

* **Status:** Accepted
* **Date:** 2026-12-16
* **Deciders:** Homelab Maintainer
* **Scope:** DHCPv4 Services & Local DNS Integration (`OPNsense`)

---

## Context

With ISC DHCP deprecated in OPNsense 26.7, OPNsense offers two native DHCPv4 backends: **Kea DHCP** and **Dnsmasq**. Our network requires declarative Ansible management for `.200`–`.249` DHCP pools across `LAN` (`10.10.10.0/24`) and VLANs `20`–`50`, while keeping **Unbound** bound to port `53` on all interfaces as the sole recursive resolver and DNSBL filter (see `ADR-003`).

---

## Decision

We will use **Dnsmasq** for DHCPv4 lease assignment across `LAN` and VLANs `20`–`50`, and move Dnsmasq's built-in DNS listener to **port `53053`** so **Unbound** retains exclusive ownership of **port `53`**.

### Core Reasoning
1. **Mature `oxlorg.opnsense` Automation Support:** `oxlorg.opnsense.dnsmasq_general` and `oxlorg.opnsense.dnsmasq_range` provide idempotent, declarative API management for enabling interfaces, setting DHCP ranges (`.200`–`.249`), and configuring DHCP options.
2. **Clean Port Separation with Unbound (`53053` vs. `53`):** Shifting Dnsmasq DNS to `53053` prevents port `53` bind conflicts with Unbound while allowing Unbound to query Dnsmasq on `127.0.0.1:53053` if local DHCP lease hostname resolution (`dhcp_fqdn: true`) is needed later.

---

## Rejected Options

* **Kea DHCP:** Rejected because Kea adds heavier JSON-style subnet/pool boilerplate, lacks seamless local DNS lease registration without extra control-agent glue, and is less straightforward to manage declaratively across multiple VLANs via `oxlorg.opnsense` compared to Dnsmasq.

---

## Consequences

* **Positive:** Simple, lightweight DHCPv4 service across all five VLANs, full Ansible convergence via `oxlorg.opnsense`, and zero port contention with Unbound on port `53`.
* **Negative / Maintenance:** Dnsmasq must always remain configured on a non-standard port (`53053`); resetting Dnsmasq DNS port to `0` or `53` would conflict with Unbound on `10.10.X.1:53`.
* **Drift & Stray Pools:** The Ansible role asserts that each managed interface has exactly one matching Dnsmasq range (`verify.yml`), detecting manually added stray pools without automatically purging them—requiring manual removal if an unmanaged pool is introduced.
