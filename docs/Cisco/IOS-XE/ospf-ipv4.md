# OSPF IPv4

## Overview

```mermaid

flowchart LR
    FGT["FortiGate<br/>192.168.10.254<br/>(IPv4 default next hop)"]

    subgraph Area0["OSPF Area 0 — Keychain: OSPF_KEYS (Key 1, HMAC-SHA-256)"]
        direction LR

        subgraph SW3850["LAB_3850 (RID 10.1.1.1)"]
            LO0["Loopback0<br/>10.1.1.1/32<br/>Passive + Auth"]
            GI144["Gi1/0/44<br/>10.100.129.1/30<br/>Active P2P + Auth"]
            V10["Vlan10<br/>192.168.10.0/24<br/>Passive + Auth"]
            V20["Vlan20<br/>10.1.20.0/24<br/>Passive + Auth"]
            V30["Vlan30<br/>10.1.30.0/24<br/>Passive + Auth"]
        end

        subgraph RTR2901["LAB_2901 (RID 10.1.1.2)"]
            LO1["Loopback1<br/>10.1.1.2/32<br/>Passive + Auth"]
            GI00["Gi0/0<br/>10.100.129.2/30<br/>Active P2P + Auth"]
            GI01["Gi0/1 (802.1Q Trunk)"]
            S101["Gi0/1.101<br/>10.100.130.253/24<br/>Passive + Auth"]
            S102["Gi0/1.102<br/>172.16.0.253/24<br/>Passive + Auth"]
            S103["Gi0/1.103<br/>192.168.235.253/24<br/>Passive + Auth"]
        end
    end

    GI144 == "OSPF Hello / Adjacency<br/>10.100.129.0/30, point-to-point" ==> GI00
    GI01 --- S101
    GI01 --- S102
    GI01 --- S103
    V10 -. "0.0.0.0/0 static, originated into OSPF" .-> FGT
```

See [OSPFv3 IPv6](ospf-ipv6.md) for the IPv6 configuration on the same transit link.

---

## Interfaces

Cisco LAB_2901 Remote site

- GigabitEthernet0/0 - `10.100.129.2 255.255.255.252`
- loopback 1 - `10.1.1.2 255.255.255.255`
- Data vlan 101 - `10.100.130.0 255.255.255.0`
- Voice vlan 102 - `172.16.0.0 255.255.255.0`
- Guest vlan 103 - `192.168.235.0 255.255.255.0`

Cisco 3850 Home site

- GigabitEthernet1/0/44 - `10.100.129.1 255.255.255.252`
- loopback 0 - `10.1.1.1 255.255.255.255`
- data vlan 10 - `192.168.10.0 255.255.255.0`
- voice vlan 20 - `10.1.20.0 255.255.255.0`
- guest vlan 30 - `10.1.30.0 255.255.255.0`

---

## Security Overview

Configure authentication on every OSPF-enabled SVI, including passive interfaces.

**Reasons:**

- Consistency: Every OSPF-enabled interface has an explicit authentication policy.
- Defense in depth: If someone later removes passive-interface, authentication is already configured.
- Configuration auditing: It's easy to verify that authentication is consistently applied.
- Future-proofing: You won't accidentally introduce an unauthenticated OSPF adjacency when changing interface behavior.

**Bottom line:** configure the key chain on all OSPF-enabled SVIs, passive or otherwise. It's a reasonable security baseline.

---

!!! note
    IOS-XE 16.12 (the last 3850 train) and IOS 15.5 on the 2901 only support type 0 or type 7 for a key chain `key-string`. With `service password-encryption` the key is saved as `type 7`, which is encoding, not encryption, and there is no type 6 option for key chains on these releases. Treat every saved copy of the running config (TFTP/HTTP backups, archive, kron jobs) as containing a decodable key, and rotate the key if a copy leaves the lab.

---

## Physical & Logical Topology

- **Transit Link (/30):** Point-to-point routed link (`10.100.129.0/30`) between `LAB_3850` (`GigabitEthernet1/0/44` — `10.100.129.1`) and `LAB_2901` (`GigabitEthernet0/0` — `10.100.129.2`), configured as OSPF network type point-to-point.
- **VLAN Subinterfaces:** 802.1Q trunking on `LAB_2901` `GigabitEthernet0/1` (`.101`, `.102`, `.103`) serving downstream VLAN subnets.
- **Loopback Interfaces:** Dedicated `/32` loopbacks (`Loopback1` `10.1.1.2/32` on `LAB_2901` and `Loopback0` `10.1.1.1/32` on `LAB_3850`) providing always-up control-plane, management, and OSPF Router ID anchors.
- **Default Route:** The 3850's static `0.0.0.0/0` to the FortiGate (`192.168.10.254`) is advertised into OSPF. The 2901 learns its default route from OSPF and has no static default.

---

## HMAC-SHA-256 Key-Chain Security

- Uses `key chain OSPF_KEYS` with `key 1` and `cryptographic-algorithm hmac-sha-256` on both `LAB_2901` and `LAB_3850` (RFC 5709 cryptographic authentication).
- OSPFv3 uses the same algorithm with its own key chain (`OSPFV3_KEYS`), so MD5 isn't used anywhere in the routing design.
- Authentication is enabled per interface with `ip ospf authentication key-chain OSPF_KEYS`. The interface binding turns on cryptographic authentication by itself, so `area 0 authentication message-digest` is not configured. It was a holdover from the MD5 design and has been removed.
- Bind the key chain to **every** OSPF-participating interface (including the loopbacks and the passive subinterfaces `Gi0/1.101`–`.103`) so no interface is left unauthenticated if it stops being passive.

!!! note "CPU impact on the 2901"
    HMAC-SHA-256 is only computed on OSPF control packets, never on forwarded traffic. Only the transit interface sends OSPF packets (a Hello every 10 seconds plus an LSA refresh every 30 minutes), and passive interfaces send nothing. The difference between MD5 and SHA-256 at this packet rate doesn't register in `show processes cpu`.

---

## OSPF Process & Best Practices

- `passive-interface default` on both devices, with Hellos enabled only on the transit interfaces:
  - `no passive-interface GigabitEthernet0/0` on `LAB_2901`
  - `no passive-interface GigabitEthernet1/0/44` on `LAB_3850`
- `ip ospf network point-to-point` on both transit interfaces: there's no DR/BDR election on a two-router link, and the adjacency comes up faster.
- `default-information originate` on the 3850 so the default route is learned dynamically instead of set statically on the 2901.
- Router IDs set explicitly to the loopback addresses.
- Descriptions on the transit interfaces identify the far end.
- Explicit `exit` statements after each configuration block for clean staging in a text editor.

---

## Edge Router (`LAB_2901`) — Complete Configuration

```cisco
configure terminal
! Keychain
key chain OSPF_KEYS
 key 1
  key-string 0 <secret key>
  cryptographic-algorithm hmac-sha-256
 exit
exit

! Loopback Interface
interface Loopback1
 ip address 10.1.1.2 255.255.255.255
 ip ospf authentication key-chain OSPF_KEYS
exit

! Interface g0/0 (Routed Transit to LAB_3850 g1/0/44)
interface GigabitEthernet0/0
 description < P2P to LAB_3850 Gi1/0/44 >
 ip address 10.100.129.2 255.255.255.252
 ip ospf authentication key-chain OSPF_KEYS
 ip ospf network point-to-point
 no shutdown
exit

! Interface g0/1 and VLAN Subinterfaces
interface GigabitEthernet0/1
 no shutdown
exit
interface GigabitEthernet0/1.101
 encapsulation dot1Q 101
 ip address 10.100.130.253 255.255.255.0
 ip ospf authentication key-chain OSPF_KEYS
exit
interface GigabitEthernet0/1.102
 encapsulation dot1Q 102
 ip address 172.16.0.253 255.255.255.0
 ip ospf authentication key-chain OSPF_KEYS
exit
interface GigabitEthernet0/1.103
 encapsulation dot1Q 103
 ip address 192.168.235.253 255.255.255.0
 ip ospf authentication key-chain OSPF_KEYS
exit

! OSPF Process
router ospf 1
 router-id 10.1.1.2
 passive-interface default
 no passive-interface GigabitEthernet0/0
 network 10.1.1.2 0.0.0.0 area 0
 network 10.100.129.0 0.0.0.3 area 0
 network 10.100.130.0 0.0.0.255 area 0
 network 172.16.0.0 0.0.0.255 area 0
 network 192.168.235.0 0.0.0.255 area 0
exit

! No static default - learned from LAB_3850 via OSPF
no ip route 0.0.0.0 0.0.0.0 192.168.10.254
end
```

---

## Core Switch (`LAB_3850`) — Keychain, Transit & OSPF Delta

```cisco
configure terminal
key chain OSPF_KEYS
 key 1
  key-string 0 <secret key>
  cryptographic-algorithm hmac-sha-256
 exit
exit

interface Loopback0
 ip address 10.1.1.1 255.255.255.255
 ip ospf authentication key-chain OSPF_KEYS
exit

interface GigabitEthernet1/0/44
 description < P2P to LAB_2901 Gi0/0 >
 no switchport
 ip address 10.100.129.1 255.255.255.252
 ip ospf authentication key-chain OSPF_KEYS
 ip ospf network point-to-point
 no shutdown
exit

interface Vlan10
 ip ospf authentication key-chain OSPF_KEYS
exit

interface Vlan20
 ip ospf authentication key-chain OSPF_KEYS
exit

interface Vlan30
 ip ospf authentication key-chain OSPF_KEYS
exit

router ospf 1
 router-id 10.1.1.1
 passive-interface default
 no passive-interface GigabitEthernet1/0/44
 network 10.1.1.1 0.0.0.0 area 0
 network 10.1.20.0 0.0.0.255 area 0
 network 10.1.30.0 0.0.0.255 area 0
 network 10.100.129.0 0.0.0.3 area 0
 network 192.168.10.0 0.0.0.255 area 0
 default-information originate
exit
end
```

`default-information originate` without `always` only advertises the default while the 3850's own static `ip route 0.0.0.0 0.0.0.0 192.168.10.254` is in its routing table.

---

## Verification Commands

There are `aliases` listed for each command. Paste them into `config mode` to activate.

```cisco
show key chain - alias exec skc show key chain
show ip ospf interface | i HMAC|Key|Network Type|No Hellos - alias exec sospfm show ip ospf interface | i HMAC|Key|Network Type|No Hellos
show ip ospf interface brief - alias exec sospfi show ip ospf interface brief
show ip ospf neighbor - alias exec sospfne show ip ospf neighbor
show ip route ospf - alias exec sospfr show ip route ospf
show ip ospf database router - alias exec sospfdb show ip ospf database router
show run | section ospf - alias exec sospf show run | section ospf
write memory
```

---

## Verification Checklist

1. **Keychain & Algorithm:**

    ```cisco
    show key chain OSPF_KEYS
    show run | section key chain OSPF_KEYS
    ```

    *Confirm `key 1` is valid now and uses `cryptographic-algorithm hmac-sha-256`. IOS 15.5 on the 2901 doesn't show the algorithm in `show key chain`, so check the running config there.*

2. **Interface Authentication & Network Type:**

    ```cisco
    show ip ospf interface | i HMAC|Key|Network Type|No Hellos
    show ip ospf interface GigabitEthernet1/0/44 | i Network Type|Key      ! Gi0/0 on the 2901
    ```

    *Confirm every Area 0 interface shows `Sending SA: Key 1, Algorithm HMAC-SHA-256 - key chain OSPF_KEYS`, the transit interface shows `Network Type POINT_TO_POINT`, and every other interface shows `No Hellos (Passive interface)`.*

3. **Adjacency:**

    ```cisco
    show ip ospf neighbor
    ```

    *Confirm `FULL/  -` between `10.1.1.1` and `10.1.1.2`. The dash means there's no DR/BDR, which is expected on point-to-point.*

4. **Routing Table & Default Route:**

    ```cisco
    show ip route ospf
    show ip route 0.0.0.0
    ```

    *On the 2901, the default route should show `Known via "ospf 1"`, `type extern 2`, via `10.100.129.1`, with no static default present.*

5. **Check the OSPF Database:**

    ```cisco
    sospfdb self-originate - show db on the device it's run on
    sospfdb 10.1.1.1 - show db on 10.1.1.1
    sospfdb 10.1.1.2 - show db on 10.1.1.2
    show ip ospf database external 0.0.0.0
    ```

6. **Save Running Configuration:**

    ```cisco
    write memory
    ```

---

## Change Procedures

!!! warning "Changing the network type resets the adjacency"
    Changing `ip ospf network` drops the OSPFv2 adjacency and its learned routes for a few seconds (OSPFv3 isn't affected). If you manage the 2901 over SSH through a path that depends on OSPF, change the 2901 first and then the 3850. If the session drops, the change is already in running config. Alternatively, SSH to the 2901 from the 3850 at `10.100.129.2`, which is directly connected and doesn't depend on OSPF.

!!! warning "Replacing a static default with an OSPF default"
    A static route (AD 1) beats an OSPF external route (AD 110), so the OSPF default won't be installed while the static exists. Add `default-information originate` on the 3850 first, confirm the 2901 receives it with `show ip ospf database external 0.0.0.0`, then remove the static route and verify with `show ip route 0.0.0.0`.

---

## Troubleshooting

!!! warning "show ip ospf commands hang for 20–40 seconds"
    `ip ospf name-lookup` makes `show ip ospf neighbor` and `show ip ospf database` resolve every router ID through DNS. If the name server is unreachable or has no PTR records, each lookup waits for a timeout. CPU stays normal during the hang, which is the clue that the router is waiting, not working. Fix it with `no ip ospf name-lookup`, or add PTR records for the router IDs.

!!! warning "IOS 15.5 on the 2901 doesn't show the key chain algorithm"
    `show key chain` on 15.5 lists the key and lifetimes but not `cryptographic-algorithm`. Use `show run | section key chain <name>` to confirm it.

!!! warning "Recycled hardware carries old customer config"
    The 2901 came out of storage with a previous customer's static routes, DNS servers, `ip ospf name-lookup`, an ACL for their networks, an `ip http access-class` pointing at a deleted ACL, and HTTP AAA settings referencing a nonexistent method list. Run `write erase` before staging recycled hardware. If a box is already staged, audit it:

    ```cisco
    show run | i ^ip route|^ipv6 route|^snmp|^aaa|^logging|^ntp|^username|^ip domain|^ip name
    show run | section crypto|tunnel|access-list
    show run | i access-class|access-group|distribute-list
    show run | i ^ip http
    show run | i nat|zone|inspect
    ```

    Check what references an ACL before deleting it. Leftover usernames saved as `password 7` should be replaced with `algorithm-type scrypt secret`.

---

## Open Item — FortiGate Return Routes

**Status:** not resolved yet.

The 2901 now reaches the FortiGate through the OSPF default route, but internet traffic sourced from the 2901 side fails. The FortiGate needs routes back to the 2901-side prefixes via `192.168.10.253` (LAB_3850 Vlan10), and those prefixes need to be covered by its NAT policy:

- `10.1.1.0/30` (loopbacks)
- `10.100.129.0/30` (transit)
- `10.100.130.0/24`, `172.16.0.0/24`, `192.168.235.0/24` (2901 VLANs)

```cisco
ping 8.8.8.8 source Loopback1      ! from LAB_2901 once the FortiGate is updated
```

---

Notes:

- Active vs. Passive: Only Gi1/0/44 and Gi0/0 exchange OSPF Hellos (no passive-interface); all other OSPF interfaces stay passive under passive-interface default.

- Explicit Auth: Every listed interface/SVI/subinterface carries `ip ospf authentication key-chain OSPF_KEYS` with HMAC-SHA-256. No area-level authentication command is used.
