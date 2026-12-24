#!/usr/bin/env python3
"""Build CCNA_Enterprise_Network.pkt (Packet Tracer 9.0.1.0858).

Distinct enterprise topology (not Project A):
  ISP-R1 + INTERNET-SRV (203.0.113.0/29 public side)
    | 203.0.113.0/30
  HQ-EDGE-R1 --OSPF 10.255.0.0/30-- BRANCH-R1 -- BRANCH-SW1 (VLAN 50/60)
    | router-on-a-stick trunk (VLAN 10/20/30/40, native 99)
  HQ-CORE-SW1 ==EtherChannel== HQ-CORE-SW2   (Rapid PVST+, root primary/secondary)
    |\\ redundant trunks (STP) /|
  HQ-ACCESS-SW1              HQ-ACCESS-SW2
  MGMT/SALES/IT PCs          SALES/GUEST PCs + GUEST-AP + wireless laptop
  Servers (VLAN 30) hang off HQ-CORE-SW2: SRV-CORE (DNS/HTTP/FTP/Email),
  SRV-FILES (FTP).

Encoded: VLANs, trunks, EtherChannel (LACP), Rapid PVST+, inter-VLAN routing,
OSPFv2 + default-information originate, static default to ISP, DHCP pools,
NAT/PAT + static PAT for web, guest ACL + VTY ACL, SSH config, port-security,
DHCP snooping, IPv6 addressing + OSPFv3 on routers, wireless SSID association
(AP + laptop, open SSID -- set WPA2 in the GUI; PT auth enums are not safely
encodable here), server DNS/HTTP/FTP/Email.
Documented only (README): site-to-site VPN design, WPA2-PSK passphrase.

Run: ~/workspace/networking-lab/pktvenv/bin/python build_enterprise_pkt.py
"""
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.expanduser(
    "~/workspace/networking-lab/pktvenv/lib/python3.12/site-packages"))
from pkt_core.builder.lab import Lab

OUT = os.path.expanduser("~/workspace/ccna-project/CCNA_Enterprise_Network.pkt")
DNS = "172.16.30.10"

# ---------------------------------------------------------------- helpers
PORT_MAP = {
    "2911": {("GigabitEthernet0/%d" % n): ("eCopperGigabitEthernet", n)
             for n in range(3)},
    "2960-24TT": dict(
        [(("FastEthernet0/%d" % n), ("eCopperFastEthernet", n - 1))
         for n in range(1, 25)] +
        [(("GigabitEthernet0/%d" % n), ("eCopperGigabitEthernet", n - 1))
         for n in (1, 2)]),
    "PC-PT": {"FastEthernet0": ("eCopperFastEthernet", 0)},
    "Server-PT": {"FastEthernet0": ("eCopperFastEthernet", 0)},
    "AccessPoint-PT": {"FastEthernet0": ("eCopperFastEthernet", 0)},
    "Laptop-PT": {"FastEthernet0": ("eCopperFastEthernet", 0)},
}
MODELS = {}   # dev_id -> model
LINKS = []    # (a_id, a_port, b_id, b_port)


def link(lab, a, aport, b, bport):
    lab.link(a, aport, b, bport)
    LINKS.append((a, aport, b, bport))


def set_port(lab, dev, iface, **fields):
    ptype, idx = PORT_MAP[MODELS[dev]][iface]
    ports = [p for p in lab._els[dev].iter("PORT")
             if p.findtext("TYPE") == ptype]
    port = ports[idx]
    for tag, val in fields.items():
        e = port.find(tag)
        if e is None:
            e = ET.SubElement(port, tag)
        e.text = val


def set_config(lab, dev, lines):
    eng = lab._els[dev].find("ENGINE")
    for tag in ("RUNNINGCONFIG", "STARTUPCONFIG"):
        cfg = eng.find(tag)
        if cfg is None:
            cfg = ET.SubElement(eng, tag)
        for child in list(cfg):
            cfg.remove(child)
        for line in lines:
            ET.SubElement(cfg, "LINE").text = line


def common(host):
    return ["hostname " + host, "no ip domain-lookup",
            "service password-encryption", "enable secret CcnaLab123",
            "username netadmin privilege 15 secret CcnaLab123",
            "ip domain-name enterprise.local", "banner motd # Authorized access only #"]


def ssh_lines():
    return ["line console 0", " logging synchronous", " login local",
            "line vty 0 15", " login local", " transport input ssh",
            " access-class VTY-ONLY in"]


VTY_ACL = ["ip access-list standard VTY-ONLY",
           " permit 172.16.10.0 0.0.0.255", " deny any log"]

# ---------------------------------------------------------------- routers
def hq_router():
    c = common("HQ-EDGE-R1") + ["ipv6 unicast-routing"]
    # DHCP pools for HQ VLANs
    for vlan, net in ((10, "172.16.10"), (20, "172.16.20"),
                      (30, "172.16.30"), (40, "172.16.40")):
        c += ["ip dhcp excluded-address %s.1 %s.20" % (net, net),
              "ip dhcp pool VLAN%d" % vlan,
              " network %s.0 255.255.255.0" % net,
              " default-router %s.1" % net, " dns-server " + DNS,
              " domain-name enterprise.local"]
    c += ["interface GigabitEthernet0/0",
          " description WAN to ISP-R1", " ip address 203.0.113.2 255.255.255.252",
          " ip nat outside", " ipv6 address 2001:DB8:FFFF::2/64", " no shutdown",
          "interface GigabitEthernet0/1",
          " description Trunk to HQ-CORE-SW1 (router-on-a-stick)", " no ip address",
          " ip nat inside", " no shutdown"]
    for vlan, net in ((10, "172.16.10"), (20, "172.16.20"),
                      (30, "172.16.30"), (40, "172.16.40")):
        c += ["interface GigabitEthernet0/1.%d" % vlan,
              " encapsulation dot1Q %d" % vlan,
              " ip address %s.1 255.255.255.0" % net,
              " ip nat inside",
              " ipv6 address 2001:DB8:%d::1/64" % vlan,
              " ipv6 ospf 1 area 0"]
        if vlan == 40:
            c.append(" ip access-group GUEST-ISOLATION in")
    c += ["interface GigabitEthernet0/1.99",
          " encapsulation dot1Q 99 native",
          " ip address 172.16.99.1 255.255.255.0",
          "interface GigabitEthernet0/2",
          " description OSPF link to BRANCH-R1",
          " ip address 10.255.0.1 255.255.255.252",
          " ip ospf network point-to-point",
          " ipv6 address 2001:DB8:255::1/64", " ipv6 ospf 1 area 0",
          " no shutdown",
          "ip route 0.0.0.0 0.0.0.0 203.0.113.1",
          "router ospf 1", " router-id 1.1.1.1",
          " network 10.255.0.0 0.0.0.3 area 0",
          " network 172.16.0.0 0.0.255.255 area 0",
          " passive-interface GigabitEthernet0/1.10",
          " passive-interface GigabitEthernet0/1.20",
          " passive-interface GigabitEthernet0/1.30",
          " passive-interface GigabitEthernet0/1.40",
          " default-information originate",
          "ipv6 router ospf 1", " router-id 1.1.1.1",
          "ip access-list extended GUEST-ISOLATION",
          " permit udp 172.16.40.0 0.0.0.255 host 172.16.30.10 eq domain",
          " deny ip 172.16.40.0 0.0.0.255 172.16.0.0 0.0.255.255 log",
          " permit ip any any",
          "ip access-list standard NAT-INSIDE",
          " permit 172.16.0.0 0.0.255.255",
          "ip nat inside source list NAT-INSIDE interface GigabitEthernet0/0 overload",
          "ip nat inside source static tcp 172.16.30.10 80 interface GigabitEthernet0/0 8080",
          ] + VTY_ACL + ssh_lines() + ["end"]
    return c


def branch_router():
    c = common("BRANCH-R1") + ["ipv6 unicast-routing"]
    for vlan, net in ((50, "172.16.50"), (60, "172.16.60")):
        c += ["ip dhcp excluded-address %s.1 %s.20" % (net, net),
              "ip dhcp pool VLAN%d" % vlan,
              " network %s.0 255.255.255.0" % net,
              " default-router %s.1" % net, " dns-server " + DNS,
              " domain-name enterprise.local"]
    c += ["interface GigabitEthernet0/0",
          " description OSPF link to HQ-EDGE-R1",
          " ip address 10.255.0.2 255.255.255.252",
          " ip ospf network point-to-point",
          " ipv6 address 2001:DB8:255::2/64", " ipv6 ospf 1 area 0",
          " no shutdown",
          "interface GigabitEthernet0/1",
          " description Trunk to BRANCH-SW1", " no ip address", " no shutdown"]
    for vlan, net in ((50, "172.16.50"), (60, "172.16.60")):
        c += ["interface GigabitEthernet0/1.%d" % vlan,
              " encapsulation dot1Q %d" % vlan,
              " ip address %s.1 255.255.255.0" % net,
              " ipv6 address 2001:DB8:%d::1/64" % vlan,
              " ipv6 ospf 1 area 0"]
    c += ["interface GigabitEthernet0/2", " description Unused", " shutdown",
          "router ospf 1", " router-id 2.2.2.2",
          " network 10.255.0.0 0.0.0.3 area 0",
          " network 172.16.50.0 0.0.0.255 area 0",
          " network 172.16.60.0 0.0.0.255 area 0",
          " passive-interface GigabitEthernet0/1.50",
          " passive-interface GigabitEthernet0/1.60",
          "ipv6 router ospf 1", " router-id 2.2.2.2",
          ] + VTY_ACL + ssh_lines() + ["end"]
    return c


def isp_router():
    return common("ISP-R1") + [
        "interface GigabitEthernet0/0",
        " description Link to HQ-EDGE-R1",
        " ip address 203.0.113.1 255.255.255.252", " no shutdown",
        "interface GigabitEthernet0/1",
        " description Public server segment",
        " ip address 203.0.113.9 255.255.255.248", " no shutdown",
        "interface GigabitEthernet0/2", " shutdown",
        "interface Loopback0", " ip address 8.8.8.8 255.255.255.255",
        "ip route 172.16.0.0 255.255.0.0 203.0.113.2", "end"]


# ---------------------------------------------------------------- switches
VLANS = [(10, "MGMT"), (20, "SALES"), (30, "SERVERS"), (40, "GUEST"),
         (50, "BRANCH-OPS"), (60, "BRANCH-SALES"), (99, "NATIVE-MGMT")]


def switch(host, mgmt_ip, access, trunks, etherchannel=False,
           stp_root=None, snooping_trust=()):
    """access: {port: vlan}; trunks: [port]; etherchannel: Gig0/1-2 Po1."""
    c = common(host) + ["ip dhcp snooping",
                        "ip dhcp snooping vlan 10,20,30,40,50,60",
                        "spanning-tree mode rapid-pvst"]
    if stp_root:
        c.append("spanning-tree vlan 10,20,30,40,99 root %s" % stp_root)
    for vid, name in VLANS:
        c += ["vlan %d" % vid, " name " + name]
    if etherchannel:
        c += ["interface Port-channel1", " switchport mode trunk",
              " switchport trunk native vlan 99",
              " switchport trunk allowed vlan 10,20,30,40,99"]
        for p in ("GigabitEthernet0/1", "GigabitEthernet0/2"):
            c += ["interface " + p, " switchport mode trunk",
                  " switchport trunk native vlan 99",
                  " channel-group 1 mode active"]
    for p in trunks:
        c += ["interface " + p, " switchport mode trunk",
              " switchport trunk native vlan 99",
              " switchport trunk allowed vlan 10,20,30,40,50,60,99"]
    for p, vlan in sorted(access.items()):
        c += ["interface " + p, " switchport mode access",
              " switchport access vlan %d" % vlan,
              " spanning-tree portfast", " spanning-tree bpduguard enable",
              " switchport port-security", " switchport port-security maximum 2",
              " switchport port-security mac-address sticky",
              " switchport port-security violation restrict"]
    for p in snooping_trust:
        c += ["interface " + p, " ip dhcp snooping trust"]
    c += ["interface Vlan99", " ip address %s 255.255.255.0" % mgmt_ip,
          " no shutdown", "ip default-gateway 172.16.99.1"] + \
        VTY_ACL + ssh_lines() + ["end"]
    return c


# ---------------------------------------------------------------- hosts
def set_dhcp_pc(lab, dev):
    set_port(lab, dev, "FastEthernet0", IP="", SUBNET="", PORT_GATEWAY="",
             PORT_DNS="", PORT_DHCP_ENABLE="true",
             IPV6_ENABLED="true", IPV6_ADDRESS_AUTOCONFIG="true")
    eng = lab._els[dev].find("ENGINE")
    gate = eng.find("GATEWAY")
    if gate is None:
        gate = ET.SubElement(eng, "GATEWAY")
    gate.text = ""


def set_email_client(lab, dev):
    eng = lab._els[dev].find("ENGINE")
    ec = eng.find("EMAIL_CLIENT")
    if ec is None:
        ec = ET.SubElement(eng, "EMAIL_CLIENT")
    for tag, val in (("ENABLED", "1"), ("NAME", "Net Admin"),
                     ("MAIL_ID", "admin@enterprise.local"),
                     ("POP3_SERVER", DNS), ("SMTP_SERVER", DNS),
                     ("USER", "admin"), ("PASSWORD", "CcnaLab123"),
                     ("NO_OF_MAILS", "0")):
        e = ec.find(tag)
        if e is None:
            e = ET.SubElement(ec, tag)
        e.text = val


def server_services(lab, dev, core=False, ftp_user=None):
    eng = lab._els[dev].find("ENGINE")
    # DHCP server OFF on every server (routers own DHCP); drop donor pools.
    for ap in eng.iter("ASSOCIATED_PORT"):
        ds = ap.find("DHCP_SERVER")
        if ds is None:
            continue
        e = ds.find("ENABLED")
        if e is None:
            e = ET.SubElement(ds, "ENABLED")
        e.text = "0"
        pools = ds.find("POOLS")
        if pools is not None:
            for pool in list(pools):
                pools.remove(pool)
    # Drop donor-template AAA/ACS leftovers (RADIUS client 192.168.10.1,
    # default ACS user) so no stale credentials ship in the file.
    for tag in ("ACS_CLIENTS", "USERS"):
        for e in eng.iter(tag):
            for child in list(e):
                e.remove(child)
    # FTP account on both internal servers; drop the donor 'cisco' account.
    mgr = eng.find("FTP_SERVER").find("USER_ACCOUNT_MNGR")
    for acc in list(mgr.findall("ACCOUNT")):
        if acc.findtext("USERNAME") == "cisco":
            mgr.remove(acc)
    if ftp_user:
        acc = ET.SubElement(mgr, "ACCOUNT")
        for tag, val in (("USERNAME", ftp_user), ("PASSWORD", "CcnaLab123"),
                         ("PERMISSIONS", "RWDNL")):
            ET.SubElement(acc, tag).text = val
    if not core:
        return
    db = eng.find("DNS_SERVER").find("NAMESERVER-DATABASE")
    for name in ("enterprise.local", "www.enterprise.local",
                 "ftp.enterprise.local", "mail.enterprise.local"):
        rec = ET.SubElement(db, "RESOURCE-RECORD")
        for tag, val in (("TYPE", "A-REC"), ("NAME", name),
                         ("TTL", "86400"), ("IPADDRESS", DNS)):
            ET.SubElement(rec, tag).text = val
    mail = eng.find("EMAIL_SERVER")
    for tag, val in (("SMTP_DOMAIN", "enterprise.local"), ("NO_OF_USERS", "1")):
        e = mail.find(tag)
        if e is None:
            e = ET.SubElement(mail, tag)
        e.text = val
    for tag, val in (("USER0", "admin"), ("PASSWORD0", "CcnaLab123"),
                     ("NO_OF_MAILS0", "0")):
        ET.SubElement(mail, tag).text = val
    dc = eng.find("DNS_CLIENT")
    if dc is not None:
        e = dc.find("SERVER_IP")
        if e is None:
            e = ET.SubElement(dc, "SERVER_IP")
        e.text = DNS


# ---------------------------------------------------------------- build
def main():
    lab = Lab()
    lab.base.find("VERSION").text = "9.0.1.0858"
    print("pruned seed devices:", lab.prune_seed_devices())

    def add(model, name, x, y, **kw):
        dev = lab.add_device(model, name, x, y, **kw)
        MODELS[dev] = model
        return dev

    isp = add("2911", "ISP-R1", 950, 110)
    inet = add("Server-PT", "INTERNET-SRV", 1250, 110,
               pc_ip=("203.0.113.10", "255.255.255.248", "203.0.113.9"))
    hq = add("2911", "HQ-EDGE-R1", 650, 110)
    br = add("2911", "BRANCH-R1", 1600, 110)
    core1 = add("2960-24TT", "HQ-CORE-SW1", 500, 330)
    core2 = add("2960-24TT", "HQ-CORE-SW2", 850, 330)
    acc1 = add("2960-24TT", "HQ-ACCESS-SW1", 350, 560)
    acc2 = add("2960-24TT", "HQ-ACCESS-SW2", 950, 560)
    brsw = add("2960-24TT", "BRANCH-SW1", 1600, 330)
    srv = add("Server-PT", "SRV-CORE", 800, 560,
              pc_ip=(DNS, "255.255.255.0", "172.16.30.1"))
    files = add("Server-PT", "SRV-FILES", 1080, 430,
                pc_ip=("172.16.30.11", "255.255.255.0", "172.16.30.1"))
    pcs = {}
    for name, x, y in (("MGMT-PC", 120, 790), ("SALES-PC1", 330, 790),
                       ("IT-PC", 540, 790), ("SALES-PC2", 800, 790),
                       ("GUEST-PC", 1010, 790),
                       ("BRANCH-OPS-PC", 1450, 560),
                       ("BRANCH-SALES-PC", 1750, 560)):
        pcs[name] = add("PC-PT", name, x, y)
    ap = add("AccessPoint-PT", "GUEST-AP", 1220, 700)
    lap = add("Laptop-PT", "GUEST-LAPTOP", 1420, 790)

    # WAN / routed links
    link(lab, hq, "GigabitEthernet0/0", isp, "GigabitEthernet0/0")
    link(lab, isp, "GigabitEthernet0/1", inet, "FastEthernet0")
    link(lab, hq, "GigabitEthernet0/2", br, "GigabitEthernet0/0")
    link(lab, hq, "GigabitEthernet0/1", core1, "FastEthernet0/24")
    link(lab, br, "GigabitEthernet0/1", brsw, "FastEthernet0/24")
    # Core EtherChannel (2 members) + redundant access trunks (STP)
    link(lab, core1, "GigabitEthernet0/1", core2, "GigabitEthernet0/1")
    link(lab, core1, "GigabitEthernet0/2", core2, "GigabitEthernet0/2")
    link(lab, core1, "FastEthernet0/23", acc1, "FastEthernet0/23")
    link(lab, core2, "FastEthernet0/23", acc1, "FastEthernet0/24")
    link(lab, core1, "FastEthernet0/22", acc2, "FastEthernet0/23")
    link(lab, core2, "FastEthernet0/22", acc2, "FastEthernet0/24")
    # Servers on VLAN 30 (core2)
    link(lab, core2, "FastEthernet0/1", srv, "FastEthernet0")
    link(lab, core2, "FastEthernet0/2", files, "FastEthernet0")
    # Access hosts
    link(lab, acc1, "FastEthernet0/1", pcs["MGMT-PC"], "FastEthernet0")
    link(lab, acc1, "FastEthernet0/2", pcs["SALES-PC1"], "FastEthernet0")
    link(lab, acc1, "FastEthernet0/3", pcs["IT-PC"], "FastEthernet0")
    link(lab, acc2, "FastEthernet0/1", pcs["SALES-PC2"], "FastEthernet0")
    link(lab, acc2, "FastEthernet0/2", pcs["GUEST-PC"], "FastEthernet0")
    link(lab, acc2, "FastEthernet0/3", ap, "FastEthernet0")
    link(lab, brsw, "FastEthernet0/1", pcs["BRANCH-OPS-PC"], "FastEthernet0")
    link(lab, brsw, "FastEthernet0/2", pcs["BRANCH-SALES-PC"], "FastEthernet0")

    # Configs (after link(), so nothing appended later overwrites them)
    set_config(lab, hq, hq_router())
    set_config(lab, br, branch_router())
    set_config(lab, isp, isp_router())
    set_config(lab, core1, switch(
        "HQ-CORE-SW1", "172.16.99.11", access={},
        trunks=["FastEthernet0/24", "FastEthernet0/23", "FastEthernet0/22"],
        etherchannel=True, stp_root="primary",
        snooping_trust=["FastEthernet0/24", "Port-channel1"]))
    set_config(lab, core2, switch(
        "HQ-CORE-SW2", "172.16.99.12",
        access={"FastEthernet0/1": 30, "FastEthernet0/2": 30},
        trunks=["FastEthernet0/23", "FastEthernet0/22"],
        etherchannel=True, stp_root="secondary",
        snooping_trust=["Port-channel1"]))
    set_config(lab, acc1, switch(
        "HQ-ACCESS-SW1", "172.16.99.13",
        access={"FastEthernet0/1": 10, "FastEthernet0/2": 20,
                "FastEthernet0/3": 30},
        trunks=["FastEthernet0/23", "FastEthernet0/24"],
        snooping_trust=["FastEthernet0/23", "FastEthernet0/24"]))
    set_config(lab, acc2, switch(
        "HQ-ACCESS-SW2", "172.16.99.14",
        access={"FastEthernet0/1": 20, "FastEthernet0/2": 40,
                "FastEthernet0/3": 40},
        trunks=["FastEthernet0/23", "FastEthernet0/24"],
        snooping_trust=["FastEthernet0/23", "FastEthernet0/24"]))
    set_config(lab, brsw, switch(
        "BRANCH-SW1", "172.16.99.15",
        access={"FastEthernet0/1": 50, "FastEthernet0/2": 60},
        trunks=["FastEthernet0/24"], snooping_trust=["FastEthernet0/24"]))

    for pc in pcs.values():
        set_dhcp_pc(lab, pc)
    set_email_client(lab, pcs["IT-PC"])
    set_dhcp_pc(lab, lap)  # wireless profile already DHCP-enabled
    set_port(lab, srv, "FastEthernet0", PORT_DNS=DNS)
    set_port(lab, files, "FastEthernet0", PORT_DNS=DNS)
    server_services(lab, srv, core=True, ftp_user='netadmin')
    server_services(lab, files, ftp_user='fileadmin')
    server_services(lab, inet)

    # Wireless: matching SSID associates AP <-> laptop at runtime (no cable).
    print("AP wireless blocks:", lab.set_wireless(ap, ssid="Enterprise-Guest",
                                                  channel=6))
    print("laptop wireless blocks:", lab.set_wireless(lap,
                                                      ssid="Enterprise-Guest",
                                                      channel=6))

    # Power on every connected port (templates ship POWER=false on routers/AP).
    for a, aport, b, bport in LINKS:
        set_port(lab, a, aport, POWER="true")
        set_port(lab, b, bport, POWER="true")

    lab.save(OUT)
    print("saved:", OUT, os.path.getsize(OUT), "bytes,",
          len(MODELS), "devices,", len(LINKS), "cabled links + 1 wireless")


if __name__ == "__main__":
    main()
