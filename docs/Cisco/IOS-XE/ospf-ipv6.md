# OSPFv3 IPv6

## Overview

```mermaid

flowchart LR
    FGT["FortiGate<br/>FD24:42B2:12CE::2<br/>(IPv6 default next hop)"]

    subgraph Area0["OSPFv3 Area 0 - Keychain: OSPFV3_KEYS (Key 1, HMAC-SHA-256)"]
        direction LR

        subgraph SW3850["LAB_3850 (RID 10.1.1.1)"]
            LO0["Loopback0<br/>FD24:42B2:12CE:FFFF::1/128<br/>Passive + Auth"]
            GI144["Gi1/0/44<br/>FE80::1 (link-local only)<br/>Active P2P + Auth"]
            V10["Vlan10<br/>FD24:42B2:12CE::/64<br/>Passive + Auth"]
        end

        subgraph RTR2901["LAB_2901 (RID 10.1.1.2)"]
            LO1["Loopback1<br/>FD24:42B2:12CE:FFFF::2/128<br/>Passive + Auth"]
            GI00["Gi0/0<br/>FE80::2 (link-local only)<br/>Active P2P + Auth"]
        end
    end

    GI144 == "OSPFv3 Hello / Adjacency<br/>link-local, point-to-point" ==> GI00
    V10 -. "::/0 static, originated into OSPFv3" .-> FGT
```

This runs alongside [OSPF IPv4](ospf-ipv4.md) on the same transit link. OSPFv2 and OSPFv3 are separate processes with separate key chains.

---

## Addressing

| Device | Interface | IPv6 Address | OSPFv3 Role |
|---|---|---|---|
| LAB_3850 | GigabitEthernet1/0/44 | `FE80::1` link-local | Active, point-to-point |
| LAB_3850 | Loopback0 | `FD24:42B2:12CE:FFFF::1/128` | Passive |
| LAB_3850 | Vlan10 | `FD24:42B2:12CE::3/64` | Passive |
| LAB_2901 | GigabitEthernet0/0 | `FE80::2` link-local | Active, point-to-point |
| LAB_2901 | Loopback1 | `FD24:42B2:12CE:FFFF::2/128` | Passive |

- ULA: `FD24:42B2:12CE::/48`
- `FD24:42B2:12CE::/64` is VLAN 10.
- `FD24:42B2:12CE:FFFF::/64` is reserved for loopback `/128`s.

---

## Design Decisions

- **Link-local only on the transit link.** OSPFv3 forms adjacencies and installs next hops using link-local addresses, so the transit link doesn't need a global prefix. The link-local addresses are set by hand (`FE80::1` / `FE80::2`) so neighbor tables and next hops are readable instead of EUI-64.
- **`ipv6 nd ra suppress all` on the transit link.** Nothing on the link needs SLAAC, so the routers don't send Router Advertisements to each other.
- **`router ospfv3 1` with `address-family ipv6 unicast`.** This is the modern syntax, and both boxes accept it. Router IDs reuse the IPv4 IDs (`10.1.1.1` / `10.1.1.2`).
- **`passive-interface default`.** Same pattern as OSPFv2: Hellos go out only on the transit interfaces.
- **`ospfv3 network point-to-point`.** No DR/BDR election on the transit link, and the adjacency comes up faster.
- **Authentication trailer (RFC 7166) with HMAC-SHA-256.** The OSPFv3 trailer only defines HMAC-SHA algorithms. OSPFv2 uses HMAC-SHA-256 too (`OSPF_KEYS`), so MD5 isn't used anywhere in the routing design. The two protocols keep separate key chains so each key can be rotated on its own.
- **Authentication on every OSPFv3 interface, passive ones included.** Same security baseline as the IPv4 design.
- **`default-information originate` on the 3850.** The 3850's existing `ipv6 route ::/0 FD24:42B2:12CE::2` is advertised to the 2901, so the 2901 needs no static default.
- **A global `/128` loopback on the 2901.** With only link-local addresses, the 2901 can learn routes but has no global address to source traffic from. Loopback1 gives it one.

!!! note "CPU impact on the 2901"
    HMAC-SHA-256 is only computed on OSPF control packets, never on forwarded traffic. Only Gi0/0 sends OSPF packets (a Hello every 10 seconds plus an LSA refresh every 30 minutes), and passive interfaces send nothing. The difference between MD5 and SHA-256 at this packet rate doesn't register in `show processes cpu`.

!!! note "Key storage"
    As with `OSPF_KEYS`, IOS-XE 16.12 and IOS 15.5 store the `OSPFV3_KEYS` key-string as `type 7` only. Treat saved config copies as containing a decodable key.

---

## Prerequisite Checks

Confirmed on both devices before configuring:

| Check | LAB_3850 (IOS-XE 16.12.3a) | LAB_2901 (IOS 15.5(3)M4a) |
|---|---|---|
| `router ospfv3 ?` | Process ID accepted | Process ID accepted |
| `ospfv3 authentication ?` (interface) | `ipsec`, `key-chain`, `null` | `ipsec`, `key-chain`, `null` |
| `cryptographic-algorithm ?` | `hmac-sha-1/256/384/512`, `md5` | `hmac-sha-1/256/384/512`, `md5` |

```cisco
configure terminal
 router ospfv3 ?
 interface GigabitEthernet1/0/44      ! Gi0/0 on the 2901
  ospfv3 authentication ?
 exit
 key chain TEST
  key 1
   cryptographic-algorithm ?
  exit
 exit
 no key chain TEST
end
```

---

## Core Switch (`LAB_3850`) - OSPFv3 Configuration

```cisco
configure terminal
ipv6 unicast-routing

! Keychain
key chain OSPFV3_KEYS
 key 1
  key-string 0 <ospfv3 secret key>
  cryptographic-algorithm hmac-sha-256
 exit
exit

! Transit link - link-local only
interface GigabitEthernet1/0/44
 description < P2P to LAB_2901 Gi0/0 >
 ipv6 enable
 ipv6 address FE80::1 link-local
 ipv6 nd ra suppress all
 ospfv3 authentication key-chain OSPFV3_KEYS
 ospfv3 network point-to-point
 ospfv3 1 ipv6 area 0
exit

! Loopback
interface Loopback0
 ipv6 address FD24:42B2:12CE:FFFF::1/128
 ospfv3 authentication key-chain OSPFV3_KEYS
 ospfv3 1 ipv6 area 0
exit

! VLAN 10 (existing IPv6 SVI)
interface Vlan10
 ospfv3 authentication key-chain OSPFV3_KEYS
 ospfv3 1 ipv6 area 0
exit

! OSPFv3 Process
router ospfv3 1
 router-id 10.1.1.1
 address-family ipv6 unicast
  passive-interface default
  no passive-interface GigabitEthernet1/0/44
  default-information originate
 exit-address-family
exit
end
```

---

## Edge Router (`LAB_2901`) - OSPFv3 Configuration

```cisco
configure terminal
ipv6 unicast-routing

! Keychain
key chain OSPFV3_KEYS
 key 1
  key-string 0 <ospfv3 secret key>
  cryptographic-algorithm hmac-sha-256
 exit
exit

! Transit link - link-local only
interface GigabitEthernet0/0
 description < P2P to LAB_3850 Gi1/0/44 >
 ipv6 enable
 ipv6 address FE80::2 link-local
 ipv6 nd ra suppress all
 ospfv3 authentication key-chain OSPFV3_KEYS
 ospfv3 network point-to-point
 ospfv3 1 ipv6 area 0
exit

! Loopback - global source address for the 2901
interface Loopback1
 ipv6 address FD24:42B2:12CE:FFFF::2/128
 ospfv3 authentication key-chain OSPFV3_KEYS
 ospfv3 1 ipv6 area 0
exit

! OSPFv3 Process
router ospfv3 1
 router-id 10.1.1.2
 address-family ipv6 unicast
  passive-interface default
  no passive-interface GigabitEthernet0/0
 exit-address-family
exit
end
```

!!! tip "Staging order"
    Build it in this order so nothing flaps unexpectedly: key chain → link-local addresses (test with ping) → `router ospfv3 1` → attach the transit interfaces → attach the loopbacks and Vlan10. On each interface, put the `ospfv3 authentication` line before `ospfv3 1 ipv6 area 0` so the first Hellos are already authenticated.

---

## Verification Commands

There are `aliases` listed for each command. Paste them into `config mode` to activate.

```cisco
show key chain OSPFV3_KEYS - alias exec skc3 show key chain OSPFV3_KEYS
show ospfv3 interface | i MD5|Key|Address|No - alias exec sospfmv3 show ospfv3 interface | i MD5|Key|Address|No
show ospfv3 neighbor - alias exec sospf6ne show ospfv3 neighbor
show ospfv3 interface brief - alias exec sospf6i show ospfv3 interface brief
show ipv6 route ospf - alias exec sospf6r show ipv6 route ospf
show ospfv3 database - alias exec sospf6db show ospfv3 database
show run | section ospfv3 - alias exec sospf6 show run | section ospfv3
show ipv6 route ospf - alias exec sipv6r show ipv6 route ospf
write memory
```

---

## Verification Checklist

1. **Keychain & Algorithm:**

    ```cisco
    show key chain OSPFV3_KEYS
    show run | section key chain OSPFV3_KEYS
    ```

    *Confirm `key 1` is valid now and uses `cryptographic-algorithm hmac-sha-256`. IOS 15.5 on the 2901 doesn't show the algorithm in `show key chain`, so check the running config there.*

2. **Link-Local Reachability:**

    ```cisco
    ping FE80::2      ! from the 3850, Output Interface: GigabitEthernet1/0/44
    ping FE80::1      ! from the 2901, Output Interface: GigabitEthernet0/0
    ```

    *Link-local addresses aren't unique across links, so IOS prompts for the output interface.*

3. **Adjacency & Interface:**

    ```cisco
    show ospfv3 neighbor
    show ospfv3 interface GigabitEthernet1/0/44      ! Gi0/0 on the 2901
    ```

    *Confirm the neighbor is `FULL/  -` (no DR/BDR on point-to-point), `Network Type POINT_TO_POINT`, cryptographic authentication using `OSPFV3_KEYS`, and a link-local address of `FE80::1` / `FE80::2`.*

4. **Routing Table:**

    ```cisco
    show ipv6 route ospf
    ```

    *On the 2901: `O FD24:42B2:12CE::/64`, `O FD24:42B2:12CE:FFFF::1/128` and `OE2 ::/0`, all via `FE80::1, GigabitEthernet0/0`.*

    *On the 3850: `O FD24:42B2:12CE:FFFF::2/128` via `FE80::2, GigabitEthernet1/0/44`.*

5. **End-to-End Reachability:**

    ```cisco
    ! LAB_2901
    ping FD24:42B2:12CE:FFFF::1 source Loopback1
    ping FD24:42B2:12CE::3 source Loopback1
    ping FD24:42B2:12CE::1 source Loopback1

    ! LAB_3850
    ping FD24:42B2:12CE:FFFF::2 source Loopback0
    ```

    *The ping to `FD24:42B2:12CE::1` (DNS server on VLAN 10) proves a host can route its reply back through the 3850.*

6. **Save Running Configuration:**

    ```cisco
    write memory
    ```

---

## Troubleshooting

!!! warning "IOS 15.5 quirks on the 2901"
    - `show key chain` doesn't display the cryptographic algorithm. Use `show run | section key chain`.
    - `traceroute ipv6 <addr> source <intf>` fails: the router tries to resolve "ipv6" as a hostname. Leave the keyword out (`traceroute <ipv6-addr>`) or use interactive `traceroute` and answer `ipv6` at the protocol prompt.

!!! warning "Neighbor stuck in INIT or missing"
    Check that the key ID, key string and algorithm in `OSPFV3_KEYS` match on both devices.

!!! warning "Link-local ping prompts for an interface"
    A ping to an `FE80::` address asks for `Output Interface:` because the same link-local address can exist on every link. Answer with the complete transit interface name (`GigabitEthernet1/0/44` or `GigabitEthernet0/0`).

!!! warning "show commands hang"
    If `show ospfv3` or `show ip ospf` output pauses for 20-40 seconds, look for a name-lookup setting left on the box (`show run | i name-lookup`). It resolves every router ID through DNS and waits for each timeout. See the troubleshooting section in [OSPF IPv4](ospf-ipv4.md).

### Isolating an IPv6 internet reachability failure

Use these to tell whether the problem is in OSPFv3 or at the edge:

```cisco
! LAB_3850 - does the edge handle each source prefix?
ping ipv6 google.com source Vlan10       ! FD24:42B2:12CE::/64
ping ipv6 google.com source Loopback0    ! FD24:42B2:12CE:FFFF::/64

! LAB_2901 - where does the path stop?
traceroute 2607:F8B0:4007:80B::200E
```

- **Vlan10 succeeds, Loopback0 fails:** the edge handles the VLAN 10 prefix but has no route or NAT66 rule for the loopback prefix.
- **Both fail:** the edge's IPv6 setup is the problem, not OSPFv3.
- **The traceroute stops after the 3850** (`1 FD24:42B2:12CE:FFFF::1`, then `2 * * *`): packets reach the edge, and the edge can't return replies to the source prefix.

---

## Open Item - IPv6 Internet Access from the Loopback Prefix

**Status:** not resolved yet.

Internal IPv6 reachability works. Pings to internet IPv6 addresses sourced from `FD24:42B2:12CE:FFFF::2` fail:

```text
LAB_2901#traceroute 2607:F8B0:4007:80B::200E
  1 FD24:42B2:12CE:FFFF::1 0 msec 0 msec 0 msec
  2  *  *  *
```

Traffic reaches the 3850 and is forwarded to the FortiGate (`FD24:42B2:12CE::2`), which doesn't respond. ULA addresses can't be routed on the internet, so the FortiGate needs two things for `FD24:42B2:12CE:FFFF::/64`:

1. A static route back: `FD24:42B2:12CE:FFFF::/64` via `FD24:42B2:12CE::3`.
2. The prefix added to the NAT66 / NPTv6 policy that already covers `FD24:42B2:12CE::/64`.

---

Notes:

- Active vs. Passive: Only Gi1/0/44 and Gi0/0 exchange OSPFv3 Hellos; Loopback0, Loopback1 and Vlan10 are passive under `passive-interface default`.

- Explicit Auth: Every OSPFv3 interface carries `ospfv3 authentication key-chain OSPFV3_KEYS`.

- Other IPv6 SVIs on the 3850 (Vlan12, 40, 41, 42) are not in OSPFv3. They have only link-local or DHCP addresses, so there's no static prefix to advertise. If one gets a ULA `/64`, add it the same way as Vlan10.
