# Testing checklist — CCNA_Enterprise_Network.pkt

Run these in **Cisco Packet Tracer 9.0.1.0858** (the version the file is
stamped for). Give the topology a minute to converge after opening
(OSPF adjacencies, STP, DHCP). These checks prove the runtime behavior that
local decode verification cannot.

## 1. DHCP per VLAN

On each PC, open **Desktop → IP Configuration** (DHCP should already be
selected) and confirm an address in the right subnet, gateway `.1`, and DNS
`172.16.30.10`. Pools exclude `.1`–`.20`, so leases start at `.21`.

- [ ] `MGMT-PC` → 172.16.10.x, gateway 172.16.10.1
- [ ] `SALES-PC1` and `SALES-PC2` → 172.16.20.x, gateway 172.16.20.1
- [ ] `IT-PC` → 172.16.30.x, gateway 172.16.30.1
- [ ] `GUEST-PC` → 172.16.40.x, gateway 172.16.40.1
- [ ] `BRANCH-OPS-PC` → 172.16.50.x, gateway 172.16.50.1
- [ ] `BRANCH-SALES-PC` → 172.16.60.x, gateway 172.16.60.1
- [ ] `GUEST-LAPTOP` associates to SSID `Enterprise-Guest` and gets
      172.16.40.x by DHCP
- [ ] On `HQ-EDGE-R1`: `show ip dhcp binding` lists the HQ leases;
      same on `BRANCH-R1` for the branch leases

## 2. Connectivity (inter-VLAN and branch)

From `SALES-PC1` (Command Prompt):

- [ ] `ping 172.16.10.1` — gateway reachable
- [ ] Ping `MGMT-PC` and `IT-PC` addresses — inter-VLAN routing works
- [ ] Ping `BRANCH-OPS-PC` and `BRANCH-SALES-PC` addresses — OSPF path to
      the branch works
- [ ] `ping 8.8.8.8` — internet reachable through NAT
- [ ] `tracert 172.16.50.1` — path goes HQ-EDGE-R1 → BRANCH-R1

## 3. OSPF and routing tables

- [ ] `HQ-EDGE-R1`: `show ip ospf neighbor` shows BRANCH-R1 (2.2.2.2) in
      **FULL** state
- [ ] `BRANCH-R1`: `show ip ospf neighbor` shows HQ-EDGE-R1 (1.1.1.1) FULL
- [ ] `BRANCH-R1`: `show ip route` — HQ networks (172.16.10.0/24 etc.)
      learned via OSPF, and a default route `0.0.0.0/0` via 10.255.0.1
      (originated by HQ)
- [ ] `HQ-EDGE-R1`: `show ip route` — branch networks via OSPF, default
      route via 203.0.113.1 (ISP)

## 4. Services on SRV-CORE (172.16.30.10)

From `SALES-PC1`:

- [ ] `ping www.enterprise.local` — DNS resolves to 172.16.30.10 and replies
- [ ] Web browser → `www.enterprise.local` — HTTP page loads
- [ ] Command Prompt → `ftp ftp.enterprise.local`, log in as `netadmin` /
      `CcnaLab123`, `dir` lists files
- [ ] `ftp 172.16.30.11` log in as `fileadmin` / `CcnaLab123` (SRV-FILES)

From `IT-PC`:

- [ ] Email client is preconfigured (`admin@enterprise.local`); send a mail
      to yourself and click **Receive** — it arrives

## 5. Guest isolation ACL

From `GUEST-PC` (VLAN 40):

- [ ] `ping 8.8.8.8` — **works** (internet via NAT is allowed)
- [ ] `ping 172.16.30.10` — **fails** (guest ACL blocks private LAN)
- [ ] `ping www.enterprise.local` — name still **resolves** (DNS to
      SRV-CORE is permitted) but the ping itself fails
- [ ] `HQ-EDGE-R1`: `show access-lists` — GUEST-ISOLATION shows deny matches

## 6. EtherChannel and STP

- [ ] `HQ-CORE-SW1` and `HQ-CORE-SW2`: `show etherchannel summary` —
      Port-channel1 is up (SU) with both GigabitEthernet members bundled (P)
- [ ] `show spanning-tree` on HQ-CORE-SW1 — it is root for VLANs
      10/20/30/40/99; HQ-CORE-SW2 shows the root via the EtherChannel
- [ ] One redundant access uplink shows as blocking (BLK) — no loops,
      hosts still reachable
- [ ] Shut one EtherChannel member on HQ-CORE-SW1
      (`interface GigabitEthernet0/1` → `shutdown`), confirm cross-VLAN
      pings still work, then `no shutdown` to restore

## 7. NAT

After the internet pings above:

- [ ] `HQ-EDGE-R1`: `show ip nat translations` — inside-local
      172.16.x.x addresses translated to 203.0.113.2 (overload/PAT)
- [ ] From `INTERNET-SRV` web browser, open `203.0.113.2:8080` — static PAT
      forwards to SRV-CORE web (172.16.30.10:80) if Packet Tracer honors it

## 8. Security features

- [ ] `show port-security` on HQ-ACCESS-SW1/SW2 — sticky MACs learned,
      violation mode restrict
- [ ] `show ip dhcp snooping binding` on an access switch — bindings for
      connected DHCP hosts
- [ ] SSH: on a switch/router run `crypto key generate rsa` first (keys are
      not in the file), then from `MGMT-PC` try
      `ssh -l netadmin 172.16.99.11` — login works from the management
      VLAN; from `SALES-PC1` it is refused by the VTY access class

## Known limits to keep in mind while testing

- **VPN** is design intent only — there is no IPsec configuration to test.
- **Guest SSID ships open** — set WPA2-PSK in the GUEST-AP GUI before
  calling the wireless secured; the laptop will then need the passphrase.
- **SSH keys** must be generated per device (step 8) before SSH works.
