# CCNA Enterprise Network

A designed and documented CCNA-level enterprise network project by **Ibrahim Arafa**, covering switching, routing, network services, IPv6, wireless, and network security.

> This is a learning and portfolio project. It documents the design and configuration approach for an enterprise network; it is not a deployment in a real company environment.

## Project Overview

This project brings together the core topics of the CCNA curriculum in one enterprise network design. It focuses on building a segmented, redundant, and secure network and on documenting how each part is configured and verified.

## Topology and Design Goals

- Segment users and services into separate VLANs by department or function.
- Provide redundant switching paths without loops.
- Aggregate links for higher bandwidth and resilience.
- Route between sites and VLANs with a scalable routing protocol.
- Automate address assignment and name resolution for end devices.
- Control traffic between segments with access control lists.
- Support both IPv4 and IPv6 connectivity.
- Include wireless access and secure remote access concepts.

## Switching

### VLANs and Inter-VLAN Routing

- VLAN creation and access/trunk port configuration
- 802.1Q trunking between switches
- Inter-VLAN routing so departments can communicate in a controlled way

### Spanning Tree Protocol (STP)

- Loop prevention in redundant switch topologies
- Root bridge placement and port roles/states
- PortFast and BPDU Guard concepts for access ports

### EtherChannel

- Link aggregation between switches for bandwidth and redundancy
- LACP-based negotiation

## Routing

### OSPF

- Single-area and multi-area OSPF design concepts
- Router IDs, neighbor adjacencies, and route verification
- Default route advertisement

### Static Routing

- Static and default routes where dynamic routing is not required

## Network Services

- **DHCP** - automatic IPv4 address assignment for clients
- **NAT/PAT** - private-to-public address translation for Internet access
- **DNS** - name resolution for internal and external hosts
- **HTTP** - web server access for internal users
- **FTP** - file transfer service
- **Email** - mail service concepts (SMTP/POP3)

## IPv6

- IPv6 addressing and subnetting
- Stateless Address Autoconfiguration (SLAAC) and DHCPv6 concepts
- IPv6 routing alongside IPv4 (dual stack)

## Wireless

- Wireless LAN design concepts
- SSIDs, WPA2/WPA3 security, and access point placement
- Wireless controller (WLC) fundamentals

## Security and VPN

- **ACLs** - standard and extended access control lists to filter traffic between VLANs and toward servers
- Port security and DHCP snooping concepts
- SSH for secure device management instead of Telnet
- VPN concepts for secure remote access and site-to-site connectivity

## Troubleshooting and Verification

Useful verification steps for this design include:

- `show vlan brief` and `show interfaces trunk` to verify VLANs and trunking
- `show spanning-tree` to verify STP roles and states
- `show etherchannel summary` to verify link aggregation
- `show ip ospf neighbor` and `show ip route` to verify routing
- `show ip dhcp binding` to verify address assignment
- `show ip nat translations` to verify NAT/PAT
- `show access-lists` to verify ACL matches
- `ping` and `traceroute`/`tracert` for end-to-end connectivity checks

## Skills Demonstrated

- Enterprise network design and IP addressing/subnetting
- Cisco IOS switch and router configuration
- VLANs, STP, and EtherChannel
- OSPF and static routing
- DHCP, DNS, NAT/PAT, HTTP, FTP, and email services
- ACLs and network security fundamentals
- IPv6, wireless, and VPN concepts
- Structured troubleshooting and verification

## Repository Contents

Configuration files, topology diagrams, and supporting documentation for this project will be added to this repository.

## Author

**Ibrahim Arafa** - CCNA training completed at Creativa Mansoura (September-December 2026).
