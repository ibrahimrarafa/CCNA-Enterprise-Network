# Verification note — CCNA_Enterprise_Network.pkt

Built locally with the packet-tracer-pkt-format toolkit
(`~/workspace/networking-lab/pktvenv`). Not opened in real Packet Tracer
(not available in this environment) — Himaa's open-and-test pass in
Packet Tracer 9.0.1.0858 is still required.

## Results (2026-12-25)

- File: `CCNA_Enterprise_Network.pkt`, 95,600 bytes, version stamp
  9.0.1.0858.
- Decoded back with `verify_enterprise_pkt.py`: **all checks PASS** —
  20 devices (3 routers, 5 switches, 7 PCs, 3 servers, 1 access point,
  1 laptop), 21 cabled links + 1 wireless association (SSID
  `Enterprise-Guest` on AP and laptop), IOS configs present on all
  8 network devices with startup = running (561 running-config lines
  total), DHCP clients and static server IPs as designed, DNS records,
  email domain, HTTP enabled, FTP accounts exactly `netadmin` +
  `fileadmin`, no donor-template AAA leftovers.
- Round-trip: re-encoding the decoded XML and decoding again preserves
  20 devices, 21 links, and the version stamp.
- `pkt audit`: **PASSED** (0 failures, 0 warnings); 20 distinct device
  names, 4 distinct DNS records, 2 distinct FTP accounts.

## Honest limits

- Encoded: VLANs/trunks, LACP EtherChannel, Rapid PVST+, inter-VLAN
  routing, OSPFv2/OSPFv3 config, DHCP, NAT/PAT + static PAT, ACLs, SSH
  config (keys still to generate), port-security, DHCP snooping, IPv6
  addressing, wireless SSID association, DNS/HTTP/FTP/Email services.
- Documented only: IPsec site-to-site VPN design, WPA2-PSK passphrase
  (AP ships open), SSH RSA key generation.
- Runtime behavior (DHCP leases, OSPF adjacency, STP blocking, NAT
  translation, wireless association) is configured but unproven until
  opened in real Packet Tracer; see the test list in `README.md`.
