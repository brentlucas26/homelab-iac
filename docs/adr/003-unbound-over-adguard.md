# ADR-003: Unbound DNS over AdGuard Home on OPNsense

## Status
Accepted

## Context
The homelab requires local DNS resolution (split-horizon/host overrides for internal services across VLANs) alongside network-wide ad and tracker blocking, with full declarative configuration management via Ansible.

## Decision
We will use OPNsense's native **Unbound DNS** service with built-in DNSBL (DNS Blocklists) rather than deploying AdGuard Home as a third-party plugin or separate container.

## Rejected Options
* **AdGuard Home (OPNsense Plugin):** Rejected because it relies on a third-party community repository (`mimugmail`), introduces an extra service layer and port-forwarding complexity alongside Unbound, and lacks clean native Ansible module support in `oxlorg.opnsense`.
* **Standalone AdGuard Home Container/VM:** Rejected to avoid creating a circular dependency where core network DNS depends on downstream compute/hypervisor availability during firewall reboots or maintenance.

## Consequences
* **Positive:** Zero third-party plugin repositories required on the firewall; native integration with OPNsense DHCP/static leases and host overrides; and first-class Ansible automation support via `oxlorg.opnsense` Unbound modules.
* **Negative / Maintenance:** Lacks AdGuard Home's real-time query log UI and per-client toggle dashboard, relying instead on OPNsense's standard Unbound reporting and static blocklist feeds.
