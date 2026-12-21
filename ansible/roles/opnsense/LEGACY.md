# LEGACY migration

Run from the WSL checkout under `ansible/`. The inventory defaults to staging.
VLAN 60 uses the discovered OPT identifier on igb0. Expect opt5 on the t740.
The gateway is 192.168.60.1/24 during staging and 192.168.1.1/24 after cutover.
Both use .50 through .75 for dynamic leases. PLEX_HOST tracks .111 on the active subnet.

## Before applying

1. Save the Spectrum leases and forwards and an OPNsense backup off-box.
   Confirm automatic outbound NAT and check that the dynamic pool is free.
2. Complete `inventory/group_vars/opnsense/legacy.yml` against Spectrum and the
   following read-only Proxmox command. Include stopped guests. Confirm CT 106
   uses its WAN MAC. Resolve CT 125 or remove it if retired. Leave static
   .151 out. Keep VMIDs stable for rollback.
   ```sh
   for id in $(pct list | awk 'NR>1 {print $1}'); do
     echo "$id"
     pct config "$id" | grep -E '^net[0-9]+:.*bridge=vmbr0(,|$)'
   done
   ```
3. Confirm admin addresses before changing Proxmox firewall, SSH key restrictions
   and fail2ban. Inventory uses .10 and .5 on HOME while the plan lists .10 and .11.
   Resolve the stale vmbr2 management route and keep console access available.
4. Check inventory offline. The second command requires all leases.
   ```sh
   ansible-playbook -i inventory/hosts.yml playbooks/legacy-check.yml -l opnsense_t740
   ansible-playbook -i inventory/hosts.yml playbooks/legacy-check.yml -l opnsense_t740 -e '{"opnsense_legacy_enabled":true}'
   ```

## Apply and verify

Tag VLAN 60 on the switch uplink. Leave Proxmox connected to Spectrum during staging.
The following command applies the entire OPNsense role, including the SSH play.

```sh
ansible-playbook -i inventory/hosts.yml playbooks/opnsense.yml -l opnsense_t740,opnsense_t740_ssh
```

Repeat for zero changes. Append `--tags verify` for read-only verification.
At cutover, move the modem to igb3, confirm public WAN and HOME internet, then
set `opnsense_legacy_enabled: true` in the OPNsense group vars and rerun.
This changes the gateway, enables reservations and turns on WAN private/bogon blocking.
Only recreate confirmed inbound forwards manually. Move nic0 to an untagged
VLAN 60 access port with PVID 60. Check leases, DNS, HOME admin access,
Plex, tunnel origins, VPN kill switch and inter-VLAN isolation. Avoid a host reboot.

## Roll back

Disable LEGACY in OPNsense **before** reconnecting WAN to Spectrum.
Restore Proxmox and WAN cabling, then set the flag false and apply again.
This restores the placeholder and removes managed leases by CT description.
Verify HOME, tunnel health and guest addresses. Remove any manual cutover forwards.
