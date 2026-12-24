# Device configurations

Per-device IOS configurations extracted directly from
`CCNA_Enterprise_Network.pkt` (decoded running configuration; the startup
configuration stored in the file is identical). Nothing here is hand-edited
after extraction, so these files match what Packet Tracer loads.

| Device | Role | File | Config lines |
| --- | --- | --- | --- |
| HQ-EDGE-R1 | HQ edge router: inter-VLAN routing, DHCP, NAT/PAT, ACLs, OSPF | [HQ-EDGE-R1.txt](HQ-EDGE-R1.txt) | 109 |
| BRANCH-R1 | Branch router: VLAN 50/60 gateway, DHCP, OSPF | [BRANCH-R1.txt](BRANCH-R1.txt) | 64 |
| ISP-R1 | Simulated ISP router, 8.8.8.8 loopback | [ISP-R1.txt](ISP-R1.txt) | 21 |
| HQ-CORE-SW1 | HQ core switch, STP root primary, EtherChannel Po1 | [HQ-CORE-SW1.txt](HQ-CORE-SW1.txt) | 68 |
| HQ-CORE-SW2 | HQ core switch, STP root secondary, server access ports | [HQ-CORE-SW2.txt](HQ-CORE-SW2.txt) | 80 |
| HQ-ACCESS-SW1 | HQ access switch, VLAN 10/20/30 hosts | [HQ-ACCESS-SW1.txt](HQ-ACCESS-SW1.txt) | 78 |
| HQ-ACCESS-SW2 | HQ access switch, VLAN 20/40 hosts + guest AP | [HQ-ACCESS-SW2.txt](HQ-ACCESS-SW2.txt) | 78 |
| BRANCH-SW1 | Branch access switch, VLAN 50/60 hosts | [BRANCH-SW1.txt](BRANCH-SW1.txt) | 63 |

Total: 561 running-config lines across the 8 IOS devices.

Notes:

- Lab-only credentials (`CcnaLab123`, user `netadmin`) are already documented
  in the project README; they are not real-world secrets.
- SSH is configured (username, domain name, VTY `transport input ssh`,
  management-VLAN access class), but RSA keys still need
  `crypto key generate rsa` on each device inside Packet Tracer before SSH
  logins work.
- Hosts, servers, and the guest access point have no IOS configuration;
  their settings (DHCP clients, static server IPs, DNS/HTTP/FTP/Email
  services, SSID `Enterprise-Guest`) live in the `.pkt` itself and are
  described in the main README.
