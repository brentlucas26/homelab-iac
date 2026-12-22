# LEGACY migration

Run from the WSL checkout under `ansible/`. The inventory now targets the public WAN and live LEGACY subnet.
VLAN 60 uses the discovered OPT identifier on igb0. Expect opt5 on the t740.
The gateway is 192.168.60.1/24 during staging and 192.168.1.1/24 after cutover.
Both use .50 through .75 for dynamic leases. PLEX_HOST tracks .111 on the active subnet.

## Before applying

1. Save the Spectrum leases and forwards and an OPNsense backup off-box.
   Confirm automatic outbound NAT and check that the dynamic pool is free.
2. Complete `inventory/group_vars/opnsense/legacy.yml` against Spectrum and the
   following read-only Proxmox command. Include stopped guests. Confirm CT 106
   uses its WAN MAC. Leave static
   .151 out. Keep VMIDs stable for rollback.
   ```sh
   for id in $(pct list | awk 'NR>1 {print $1}'); do
     echo "$id"
     pct config "$id" | grep -E '^net[0-9]+:.*bridge=vmbr0(,|$)'
   done
   ```
3. Prepare Proxmox access from the console. Use the two HOME addresses in
   `inventory/group_vars/opnsense/vars.yml` under `opnsense_home_admin_hosts`.
   Resolve the stale vmbr2 management route and keep console access available.

   - Add `10.10.40.10` (workstation) and `10.10.40.5` (laptop) to the Proxmox
     `admin` IPSet. Duplicate the host allow rules sourced from `+lan` for
     `+admin`, preserving protocols and ports. Keep the Beszel rule separate.
   - On the automation key in `authorized_keys`, set
     `from="192.168.1.208,10.10.40.10,10.10.40.5"`. Preserve all other key
     options and retain the Spectrum source for rollback.
   - Append `10.10.40.10 10.10.40.5` to the existing fail2ban `ignoreip`
     list for `sshd`, `proxmox` and `proxmenux`. Reload fail2ban and check
     each jail with `fail2ban-client get <jail> ignoreip`.
   - After cutover, test SSH and the web UI from both admin devices.
     Confirm an ordinary HOME client cannot reach the Proxmox UI.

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
set both `opnsense_legacy_enabled` and `opnsense_wan_block_private_bogons` to true in the OPNsense group vars and rerun.
This changes the gateway, enables reservations and turns on WAN private/bogon blocking.
Move nic0 to switch port 3, untagged VLAN 60 with PVID 60. Check leases, DNS, HOME admin access,
Plex, tunnel origins, VPN kill switch and inter-VLAN isolation. Avoid a host reboot.

### WAN port forwards

After cutover, confirm both targets in the LEGACY leases. Crafty was stopped
when inventoried. Verify CT 123 still owns `192.168.1.12` and the Minecraft
server is listening on TCP 25566 before enabling its forward.

Each entry in `opnsense_port_forwards` specifies a protocol and port.
Minecraft and Plex resolve their VMIDs through LEGACY leases. The
[Xbox forward](t740.md#xbox-nat-on-port-4) uses the IoT reservation directly.
The role leaves existing GUI rules alone while `opnsense_manage_port_forwards`
is false. To transfer ownership, export a backup and inspect WAN destination NAT.
Rename matching rules to `ANSIBLE WAN Minecraft` and `ANSIBLE WAN Plex` so
the module can match by description. Check that each appears exactly once
in the destination NAT API. Resolve any conflicting entries before applying.

Enable `opnsense_manage_port_forwards`, run the playbook above with
`--tags verify --check` to detect differences, then apply and verify again.
Expect one redirect and one associated pass rule per service. Verify the
destination is WAN address and no broader manual pass remains.

| Service | WAN protocol and port | Redirect target | Target port |
| --- | --- | --- | --- |
| Minecraft (Crafty, CT 123) | TCP 25566 | 192.168.1.12 | 25566 |
| Plex (CT 116) | TCP 32400 | 192.168.1.111 | 32400 |
| Xbox (IoT) | UDP 3074 | `opnsense_xbox_ip` | 3074 |

Confirm the DNS-only record for `minecraft.bloocus.us` points to the current
public WAN IP. Set the manual public port in Plex Remote Access to `32400`.
From outside the home network, join `minecraft.bloocus.us:25566` and verify
Plex reports full remote access and plays a direct stream without Relay.

### Plex and isolation checks

Rule 95 allows both HOME and the entire IoT/guest VLAN to reach `PLEX_HOST`
on TCP 32400. After cutover, test playback from a TV on each SSID. From IoT,
confirm that `192.168.1.111:32400` connects and that `192.168.1.151:8006`
and `10.10.10.1:443` remain blocked.

If TCP 32400 works but Plex uses Relay, check the [Unbound exception](../network.md#plex-local-connections).
Look up the server's actual local `plex.direct` hostname using the client's
VLAN gateway as DNS. Expect `192.168.1.111`. If the address is missing,
confirm `plex.direct` appears in **Services > Unbound DNS > Advanced > Private Domains**
and run the role with `--tags verify`. Retry playback and confirm the client
connects directly to the server.

## Roll back

1. Disable LEGACY in OPNsense **before** reconnecting WAN to Spectrum.
2. Restore Proxmox and WAN cabling. Confirm WAN is behind the Spectrum router.
3. Set `opnsense_legacy_enabled: false` to restore the placeholder subnet.
4. For the private Spectrum uplink only, set `opnsense_wan_block_private_bogons: false`.
   Keep this true when retiring LEGACY on a public WAN.
5. Apply once with both rollback settings and forward management enabled.
   Verify the CT redirects and associated rules are gone. Remove any remaining
   manual forwards. The Xbox forward is independent of LEGACY.
6. Verify HOME, tunnel health and guest addresses.

## Removing managed objects

Set `state: absent` on the existing firewall rule, alias or DHCP reservation
(including LEGACY guests). Keep the complete entry and its identifying fields
until apply and verification succeed. Then remove it from inventory.
Retire dependent rules before deleting aliases and update NAT targets before
retiring their leases. Omitting an entry alone leaves it unmanaged.
