# IPv6 Discovery, Windows App & `eza` Troubleshooting Session

**Environment:**
* **Switch:** Cisco Catalyst 3850 (`LAB_3850`, IOS-XE), managing `Vlan10` (`FE80::FA7B:20FF:FE34:A3C6`)
* **DHCPv6 Server:** Windows Server (`randc02.pu.pri`) serving stateful `IANA` leases in `fd24:42b2:12ce::/64`
* **Client OS:** macOS (`test` Wi-Fi network, utilizing SLAAC/RA + stateful DHCPv6 with Router `fe80::fa7b:20ff:fe34:a3c6`)

---

## 1. Sorting Files by Newest with `eza`

On Linux filesystems, `-s created` (`Birth` time) can behave inconsistently depending on `statx` support or `eza` build flags—even when `stat` shows a populated `Birth` timestamp. Sorting by **modified** time (`-s modified` or `-s new`) is the reliable standard.

### Commands
* **Newest at the top (reverse chronological):**
  ```bash
  eza -l -s modified -r
  # or
  eza -l -s new -r
  ```
* **Newest at the bottom (closest to prompt):**
  ```bash
  eza -l -s new
  ```
* **Useful Zsh Alias (`~/.zshrc`):**
  ```bash
  alias lt='eza -l --git --icons -s new'
  ```

---

## 2. Microsoft Remote Desktop macOS Rebrand

* Microsoft renamed **Microsoft Remote Desktop** (starting in v11.0) to **Windows App** on macOS.
* It consolidates local RDP connections with Azure Virtual Desktop, Windows 365 Cloud PCs, and Microsoft Dev Box. Existing local PC bookmarks and `.rdp` profiles carry over without requiring a Microsoft account sign-in.

---

## 3. IPv6 Link-Local Multicast Groups (`ff02::/16`) for Discovery

| Address | Group / Purpose | What Discovery It Helps With |
| :--- | :--- | :--- |
| `ff02::1` | All IPv6 nodes | Closest equivalent to an IPv4 broadcast ping; reveals active IPv6-enabled hosts and interfaces on the link. |
| `ff02::2` | All IPv6 routers | Identifies routers and L3 switches with IPv6 unicast routing enabled on the local segment. |
| `ff02::5` / `ff02::6` | OSPFv3 routers (All SPF / All DR) | Confirms OSPFv3 neighbor reachability and designated router presence on the segment. |
| `ff02::9` | RIPng routers | Checks for RIPng routing peers on the segment. |
| `ff02::a` | EIGRPv6 routers | Finds active EIGRP IPv6 peers on the link. |
| `ff02::d` | PIM routers | Detects multicast routing neighbors running PIM. |
| `ff02::12` | VRRP | Identifies active VRRP IPv6 gateway redundancy routers on the segment. |
| `ff02::16` | All MLDv2-capable routers | Confirms which routers or snooping queriers are listening for MLDv2 multicast group reports. |
| `ff02::fb` | mDNS | Discovers local Bonjour/Avahi responders (Apple devices, Linux Avahi, printers) on the segment. |
| `ff02::1:2` | DHCPv6 relays and servers | Listens on UDP port 547 for DHCPv6 messages (generally does **not** reply to ICMPv6 echo pings). |
| `ff02::1:3` | LLMNR | Identifies Windows and local hosts responding to Link-Local Multicast Name Resolution. |

### Practical IOS-XE Discovery Caveats
* **ICMPv6 echo replies are optional:** Many hosts, printers, cameras, or firewalls drop or rate-limit ICMPv6 echo requests to multicast addresses, so `ff02::1` often gives a partial picture rather than a full inventory.
* **Best active multicast targets:** `ff02::1` (All Nodes), `ff02::2` (All Routers), and `ff02::fb` (mDNS—reliably discovers Apple devices, Linux Avahi hosts, and smart devices).
* **Watch MLD snooping on switches:** If MLD snooping is active on the VLAN, multicast groups with no active listeners or queriers can be pruned, hiding non-flooded groups on switch ports.

---

## 4. Troubleshooting DHCPv6 (`ff02::1:2`) on VLAN 10

### Observed Behavior
Pinging `ff02::1:2` from `Vlan10` timed out completely, even though `randc02.pu.pri` was actively serving stateful `IANA` leases for `fd24:42b2:12ce::/64`:

```cisco
LAB_3850#ping ipv6 ff02::1:2
Output Interface: vlan10
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to FF02::1:2, timeout is 2 seconds:
Packet sent with a source address of FE80::FA7B:20FF:FE34:A3C6%Vlan10

Request 0 timed out
Request 1 timed out
Request 2 timed out
Request 3 timed out
Request 4 timed out
Success rate is 0 percent (0/5)
```

### Root Causes
1. **DHCPv6 uses UDP, not ICMPv6 Ping:** DHCPv6 clients send Solicit/Request packets to `ff02::1:2` on **UDP destination port 547**, and servers reply on **UDP port 546**. The Windows DHCP Server service binds to `ff02::1:2` at the socket layer for UDP 547, while the Windows TCP/IP stack and default Windows Defender Firewall rules drop ICMPv6 Echo Requests (`Type 128`) sent to multicast destinations.
2. **Client Addressing Behavior (SLAAC + DHCPv6):** On the macOS client (`test`), TCP/IP details showed `Router: fe80::fa7b:20ff:fe34:a3c6` (matching `LAB_3850`'s `Vlan10` link-local address) alongside multiple `/64` addresses under `fd24:42b2:12ce:0::/64` (SLAAC/privacy addresses plus stateful DHCPv6 leases).

### Verification Steps for DHCPv6 & Neighbors on VLAN 10
1. **Check DHCPv6 Service and Pool Status:**
   * On IOS-XE: `show ipv6 dhcp pool` and `show ipv6 dhcp binding`
   * On Windows Server (`randc02.pu.pri`): Verify active `IANA` leases in the DHCP MMC console under `IPv6 -> Scope [fd24:42b2:12ce::] -> Address Leases`, or run `netsh interface ipv6 show joins` to confirm `ff02::1:2` group membership.
2. **Check Router Advertisement (RA) Flags on `Vlan10`:**
   * Run `show ipv6 interface Vlan10` to check whether the `M` (Managed Address Config) and `O` (Other Config) flags are set (`ND RA managed-config flag is set` for stateful DHCPv6, or `ND RA other-config flag is set` for stateless options like DNS).
3. **Probe Server Directly & Check Learned Neighbors:**
   * Ping the Windows Server's unicast (`fd24:42b2:12ce::...`) or link-local (`fe80::...`) address directly, or run `show ipv6 neighbors Vlan10` after pinging `ff02::1` to confirm its link-local-to-MAC mapping in the switch neighbor table.

---

## 5. Cisco IOS-XE CLI Syntax & Parser Testing (`LAB_3850`)

### Syntax Tests Performed
Attempting to pass the interface name or an `interface` keyword directly after the multicast target failed on `LAB_3850`:

```cisco
LAB_3850#ping ipv6 ff02::1 Vlan10
                            ^
% Invalid input detected at '^' marker.

LAB_3850#ping ipv6 ff02::1 interface Vlan10
                           ^
% Invalid input detected at '^' marker.
```

### Supported `ping ipv6 ff02::1` Parser Options
Running `ping ipv6 ff02::1 ?` confirmed the exact keywords accepted by this IOS-XE build:

```cisco
LAB_3850#ping ipv6 ff02::1 ?
  data     specify data pattern
  dscp     specify DSCP value
  repeat   specify repeat count
  size     specify datagram size
  source   specify source address or name
  timeout  specify timeout interval
  verbose  verbose output
  <cr>     <cr>
```

### Why IOS-XE Always Prompts for `Output Interface:`
Because `ff02::0/16` is strictly link-scoped, the IPv6 routing table cannot resolve a single egress interface the way it does for global unicast prefixes. Even when passing `source vlan10`, IOS-XE still requires an explicit interface/zone binding via the interactive prompt:

```cisco
LAB_3850#ping ipv6 ff02::1 source vlan10
Output Interface: Vlan10
```

### Complete Discovery Workflow on `LAB_3850`
1. **Start Interactive Multicast Ping:**
   ```cisco
   LAB_3850#ping ipv6 ff02::1
   Output Interface: Vlan10
   ```
   *(Repeat with `ff02::fb` to specifically target mDNS/Apple responders, or `ff02::2` for routers.)*
2. **Check Learned Neighbors Immediately Afterward:**
   Multicast pings often receive ICMPv6 echo replies from only a subset of active hosts, so inspect the Neighbor Discovery cache right after the ping completes to capture all learned hosts and MAC addresses:
   ```cisco
   LAB_3850#show ipv6 neighbors Vlan10
   ```
   *Verification:* Active link-local (`fe80::...`) and `fd24:42b2:12ce::/64` entries appear on `Vl10` with their MAC addresses and neighbor state (`REACH` / `STALE`).