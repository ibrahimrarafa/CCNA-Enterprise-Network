# CCNA Enterprise Network

A designed enterprise network built in Cisco Packet Tracer as a CCNA
portfolio project, built during CCNA training at Creativa Mansoura
(September–December 2026). This is a lab design, not a real-company
deployment, and it is not a claim of CCNA certification.

![Topology diagram](topology.png)

## Contents

- `CCNA_Enterprise_Network.pkt` — the Packet Tracer topology
  (stamped for Packet Tracer 9.0.1.0858; 20 devices, 21 cabled links,
  plus one wireless association).
- `topology.png` / `topology.svg` — topology diagram (shown above).
- [`configs/`](configs/) — per-device IOS configurations extracted from
  the `.pkt` (8 devices, 561 running-config lines), with an index.
- `TESTING.md` — step-by-step checklist to run in Packet Tracer, with
  expected results.
- `build_enterprise_pkt.py` — the script that builds the `.pkt`.
- `verify_enterprise_pkt.py` — decodes the `.pkt` back and checks it.
- `VERIFICATION.md` — what was verified locally and what to test in
  Packet Tracer.

## Topology

- **HQ edge** (`HQ-EDGE-R1`, 2911): router-on-a-stick inter-VLAN routing
  for VLAN 10 MGMT, 20 SALES, 30 SERVERS, 40 GUEST (native VLAN 99),
  DHCP pools per VLAN, NAT/PAT toward the ISP, guest-isolation ACL,
  OSPF to the branch, IPv6 addressing with OSPFv3, SSH-only VTY access
  restricted to the management VLAN.
- **HQ switching**: two core 2960 switches joined by a 2-member LACP
  EtherChannel (Rapid PVST+, root primary/secondary), two access
  switches with redundant trunks to both cores, port-security (sticky,
  max 2, restrict), PortFast + BPDU Guard, DHCP snooping with trusted
  uplinks.
- **Servers** (VLAN 30): `SRV-CORE` 172.16.30.10 runs DNS
  (`enterprise.local`, `www`, `ftp`, `mail`), HTTP, FTP (`netadmin`),
  and Email (`admin@enterprise.local`); `SRV-FILES` 172.16.30.11 runs FTP
  (`fileadmin`). Lab password for accounts: `CcnaLab123`.
- **Branch** (`BRANCH-R1` + `BRANCH-SW1`): VLAN 50 BRANCH-OPS and
  VLAN 60 BRANCH-SALES, DHCP on the branch router, OSPF area 0 to HQ;
  HQ originates the default route learned from its static ISP route.
- **ISP side**: `ISP-R1` with a public server segment
  (`INTERNET-SRV` 203.0.113.10) and an 8.8.8.8 loopback, so NAT and
  internet reachability can be tested.
- **Wireless**: `GUEST-AP` on VLAN 40 with SSID `Enterprise-Guest`;
  `GUEST-LAPTOP` associates to it and takes DHCP.

Addressing: HQ/branch private space 172.16.0.0/16 (one /24 per VLAN,
gateway `.1`, DHCP from `.21`), routed link 10.255.0.0/30, IPv6
2001:db8:<vlan>::/64 per VLAN.

## Encoded vs. documented only

Encoded in the `.pkt`: everything above, including IOS configurations
(startup = running), host DHCP/static settings, and server services.

Documented only (not encoded, by design):

- **Site-to-site VPN** between HQ and branch: the design intent is an
  IPsec tunnel over the routed link; no crypto configuration is in the
  file, so do not claim a working VPN.
- **WPA2-PSK** on the guest SSID: the SSID association is encoded, but
  the AP ships open; set WPA2-PSK in the AP GUI before calling the
  wireless secured.
- **SSH keys**: VTY/username/domain configuration is present; run
  `crypto key generate rsa` on each device in Packet Tracer to enable
  SSH logins.

## Testing

See [`TESTING.md`](TESTING.md) for the full checklist with expected
results: DHCP per VLAN, inter-VLAN and branch pings, OSPF neighbors and
routes, DNS/HTTP/FTP/mail, guest ACL isolation, EtherChannel/STP checks,
NAT translations, and wireless association.

Local verification was decode-based only (`verify_enterprise_pkt.py`:
54 PASS, 0 FAIL) — the file has not yet been opened in real Packet
Tracer, so runtime behavior still needs the TESTING.md pass.
