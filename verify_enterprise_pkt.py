#!/usr/bin/env python3
"""Verify CCNA_Enterprise_Network.pkt by decoding it back."""
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter

sys.path.insert(0, os.path.expanduser(
    "~/workspace/networking-lab/pktvenv/lib/python3.12/site-packages"))
from pkt_core.codec.container import decode, decode_bytes, encode_bytes

PATH = os.path.expanduser("~/workspace/ccna-project/CCNA_Enterprise_Network.pkt")
fails = []


def check(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


c = decode(PATH)
root = ET.fromstring(c.xml)
check(root.findtext("VERSION") == "9.0.1.0858",
      "VERSION stamped 9.0.1.0858 (got %s)" % root.findtext("VERSION"))

devs = {}
for dev in root.iter("DEVICE"):
    name = next(dev.iter("NAME")).text
    devs[name] = dev
print("devices:", len(devs), sorted(devs))
check(len(devs) == 20, "20 devices")
types = Counter(d.findtext("ENGINE/TYPE") for d in devs.values())
print("types:", dict(types))

links = list(root.iter("LINK"))
print("cabled links:", len(links))
check(len(links) == 21, "21 cabled links (+1 wireless association, no cable)")

def config(name):
    eng = devs[name].find("ENGINE")
    return "\n".join((l.text or "") for l in
                     eng.find("RUNNINGCONFIG").findall("LINE"))

for name, needles in {
    "HQ-EDGE-R1": ["encapsulation dot1Q 10", "encapsulation dot1Q 40",
                   "ip dhcp pool VLAN20", "router ospf 1",
                   "default-information originate",
                   "ip nat inside source list NAT-INSIDE",
                   "ip access-list extended GUEST-ISOLATION",
                   "ipv6 router ospf 1", "transport input ssh"],
    "BRANCH-R1": ["encapsulation dot1Q 50", "ip dhcp pool VLAN60",
                  "router-id 2.2.2.2"],
    "ISP-R1": ["ip address 203.0.113.1", "ip address 8.8.8.8"],
    "HQ-CORE-SW1": ["channel-group 1 mode active",
                    "spanning-tree vlan 10,20,30,40,99 root primary",
                    "ip dhcp snooping"],
    "HQ-CORE-SW2": ["root secondary", "switchport access vlan 30"],
    "HQ-ACCESS-SW1": ["switchport access vlan 10",
                      "switchport port-security mac-address sticky"],
    "HQ-ACCESS-SW2": ["switchport access vlan 40"],
    "BRANCH-SW1": ["switchport access vlan 50", "switchport access vlan 60"],
}.items():
    cfg = config(name)
    for n in needles:
        check(n in cfg, "%s config contains %r" % (name, n))
    # startup mirrors running
    eng = devs[name].find("ENGINE")
    run = [(l.text or "") for l in eng.find("RUNNINGCONFIG").findall("LINE")]
    start = [(l.text or "") for l in eng.find("STARTUPCONFIG").findall("LINE")]
    check(run == start, "%s startup == running (%d lines)" % (name, len(run)))

# Hosts: DHCP clients; servers static
for name in ("MGMT-PC", "SALES-PC1", "IT-PC", "GUEST-PC", "BRANCH-OPS-PC"):
    ports = [p for p in devs[name].iter("PORT")
             if p.findtext("TYPE") == "eCopperFastEthernet"]
    check(ports[0].findtext("PORT_DHCP_ENABLE") == "true",
          "%s is a DHCP client" % name)
for name, ip in (("SRV-CORE", "172.16.30.10"), ("SRV-FILES", "172.16.30.11"),
                 ("INTERNET-SRV", "203.0.113.10")):
    ports = [p for p in devs[name].iter("PORT")
             if p.findtext("TYPE") == "eCopperFastEthernet"]
    check(ports[0].findtext("IP") == ip, "%s static IP %s" % (name, ip))

# Services on SRV-CORE
srv = devs["SRV-CORE"].find("ENGINE")
dns_names = [r.findtext("NAME") for r in srv.iter("RESOURCE-RECORD")]
check(sorted(dns_names) == ["enterprise.local", "ftp.enterprise.local",
                            "mail.enterprise.local", "www.enterprise.local"],
      "SRV-CORE DNS records: %s" % dns_names)
check(srv.findtext("EMAIL_SERVER/SMTP_DOMAIN") == "enterprise.local",
      "SRV-CORE email domain enterprise.local")
check(srv.findtext("HTTP_SERVER/ENABLED") == "1", "SRV-CORE HTTP enabled")
ftp_users = [a.findtext("USERNAME") for a in root.iter("ACCOUNT")]
check(sorted(ftp_users) == ["fileadmin", "netadmin"],
      "FTP accounts exactly netadmin+fileadmin (got %s)" % ftp_users)
check(b"192.168.10.1" not in c.xml, "no donor AAA leftover 192.168.10.1")

# Wireless SSID on AP + laptop
for name in ("GUEST-AP", "GUEST-LAPTOP"):
    ssids = [e.text for e in devs[name].iter("SSID")]
    check(ssids and all(s == "Enterprise-Guest" for s in ssids),
          "%s SSID Enterprise-Guest (%s)" % (name, ssids))

# Round-trip: re-encode decoded XML, decode again, compare device/link counts
rt = decode_bytes(encode_bytes(c.xml, "pkt"))
rt_root = ET.fromstring(rt.xml)
check(len(list(rt_root.iter("DEVICE"))) == 20, "round-trip: 20 devices")
check(len(list(rt_root.iter("LINK"))) == 21, "round-trip: 21 links")
check(rt_root.findtext("VERSION") == "9.0.1.0858", "round-trip: version kept")

print("file size:", os.path.getsize(PATH), "bytes")
print("RESULT:", "ALL PASS" if not fails else "%d FAILURES" % len(fails))
sys.exit(1 if fails else 0)
