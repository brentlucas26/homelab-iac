# ADR-004: OPNsense Automation Approach

## Status
Accepted

## Context
We need to automate OPNsense 26.7 network configuration (VLAN creation, interface assignments, and static IPv4 addressing) declaratively via Ansible so that configurations can be validated on a virtual test appliance (`opnsense-test`) and promoted cleanly to the bare-metal Dell Wyse T740 firewall (`igb1`) without manual drift.

## Decision
We will use a hybrid, three-stage Ansible automation pattern targeting OPNsense 26.7:
1. **Collection Selection & Pinning (`oxlorg.opnsense`):** We use the community-maintained `oxlorg.opnsense` collection pinned to a specific Git commit SHA rather than `puzzle.opnsense` (whose 4.0 release dropped key modules) or a tagged release (as no formal 26.7 release exists yet).
2. **Interface Assignments via Direct REST API (`ansible.builtin.uri`):** Because `oxlorg.opnsense.interface_assignment` is unstable and crashes on OPNsense 26.7 due to a removed `disablevlanhwfilter` schema field, we manage assignments directly against OPNsense's MVC endpoints (`/api/interfaces/assignment/search_item`, `add_item`, `set_item`, and `reconfigure`) with full convergence on descriptions.
3. **Static IPv4 Configuration via Fetch–Edit–Push (`config.xml` over SSH):** Because OPNsense 26.7 exposes no REST API endpoint for assigning static IPv4 addresses and subnets to assigned interfaces, we fetch `/conf/config.xml` to a gitignored local working directory, modify `<enable>`, `<ipaddr>`, and `<subnet>` using `community.general.xml` (`lxml`) delegated to `localhost`, push the file back with `ansible.builtin.copy`, and trigger `configctl interface reconfigure <optN>` via a handler.
4. **Safety & Post-Apply Verification:**
   * **LAN/WAN Guard:** An `ansible.builtin.assert` task verifies that every target interface identifier matches `^opt[0-9]+$` and is never `lan` or `wan` before editing `config.xml`.
   * **Backups & Local Processing:** `lxml` stays strictly on the control node (no extra packages installed on the firewall), and `copy` enforces `backup: true` on `/conf/config.xml`.
   * **Live Verification (`verify.yml`):** A final play queries `/api/interfaces/overview/interfaces_info` to assert that every target VLAN interface is `up` and serving its expected `10.10.<tag>.1/24` CIDR.

## Rejected Options
* **Manual WebUI Configuration Steps:** Rejected because hand-configuring assignments or interface IPs breaks reproducibility, introduces human error during the VM-to-T740 migration, and violates Infrastructure-as-Code principles.
* **Scraping Legacy PHP Web Pages:** Rejected because automating form submissions against legacy PHP pages is fragile and breaks silently across OPNsense UI updates.

## Consequences
* **Positive:** Full end-to-end idempotency, hardware-agnostic identifier mapping, no third-party packages added to the firewall, and automated post-deployment state verification.
* **Negative / Maintenance:** The `oxlorg.opnsense` Git SHA pin must be reviewed and bumped when upgrading OPNsense versions, and the dedicated `ansible` SSH user requires passwordless `sudo` privileges on OPNsense to write `/conf/config.xml` and run `configctl`.
