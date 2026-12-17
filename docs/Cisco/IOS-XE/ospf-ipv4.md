# OSPF IPv4

## Overview

```mermaid

flowchart LR
    subgraph Area0["OSPF Area 0 — Keychain: OSPF_KEYS (Key 1, MD5)"]
        direction LR

        subgraph SW3850["LAB_3850 (RID 10.1.1.1)"]
            LO0["Loopback0<br/>10.1.1.1/32<br/>Passive + Auth"]
            GI144["Gi1/0/44<br/>10.100.129.1/30<br/>Active Transit + Auth"]
            V10["Vlan10<br/>192.168.10.0/24<br/>Passive + Auth"]
            V20["Vlan20<br/>10.1.20.0/24<br/>Passive + Auth"]
            V30["Vlan30<br/>10.1.30.0/24<br/>Passive + Auth"]
        end

        subgraph RTR2901["LAB_2901 (RID 10.1.1.2)"]
            LO1["Loopback1<br/>10.1.1.2/32<br/>Passive + Auth"]
            GI00["Gi0/0<br/>10.100.129.2/30<br/>Active Transit + Auth"]
            GI01["Gi0/1 (802.1Q Trunk)"]
            S101["Gi0/1.101<br/>10.100.130.253/24<br/>Passive + Auth"]
            S102["Gi0/1.102<br/>172.16.0.253/24<br/>Passive + Auth"]
            S103["Gi0/1.103<br/>192.168.235.253/24<br/>Passive + Auth"]
        end
    end

    GI144 == "OSPF Hello / Adjacency<br/>10.100.129.0/30" ==> GI00
    GI01 --- S101
    GI01 --- S102
    GI01 --- S103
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

- **Transit Link (/30):** Point-to-point routed link (`10.100.129.0/30`) between `LAB_3850` (`GigabitEthernet1/0/44` — `10.100.129.1`) and `LAB_2901` (`GigabitEthernet0/0` — `10.100.129.2`).
- **VLAN Subinterfaces:** 802.1Q trunking on `LAB_2901` `GigabitEthernet0/1` (`.101`, `.102`, `.103`) serving downstream VLAN subnets.
- **Loopback Interfaces:** Dedicated `/32` loopbacks (`Loopback1` `10.1.1.2/32` on `LAB_2901` and `Loopback0` `10.1.1.1/32` on `LAB_3850`) providing always-up control-plane, management, and OSPF Router ID anchors.

---

## Explicit MD5 Key-Chain Security

- Uses `key chain OSPF_KEYS` with `key 1` and `cryptographic-algorithm md5` on both `LAB_2901` and `LAB_3850`.
- Area-wide MD5 authentication (`area 0 authentication message-digest`) is paired with explicit per-interface `ip ospf authentication key-chain OSPF_KEYS` bindings across every OSPF-participating interface.
- Explicitly bind `ip ospf authentication key-chain OSPF_KEYS` to **every** OSPF-participating interface (including `Loopback1` and passive subinterfaces `Gi0/1.101`–`.103`) so no interface falls back to default key ID `0`.

---

## OSPF Process & Best Practices

- Set `passive-interface default` on both devices and explicitly enabled Hellos only on the transit interfaces
  - `no passive-interface GigabitEthernet0/0` on `LAB_2901`
  - `no passive-interface GigabitEthernet1/0/44` on `LAB_3850`
- Added explicit `exit` statements after each configuration block for clean staging in a text editor.

---

## Edge Router (`LAB_2901`) — Complete Configuration

```cisco
configure terminal
! Keychain
key chain OSPF_KEYS
 key 1
  key-string 0 <secret key>
  cryptographic-algorithm md5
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
 area 0 authentication message-digest
 passive-interface default
 no passive-interface GigabitEthernet0/0
 network 10.1.1.2 0.0.0.0 area 0
 network 10.100.129.0 0.0.0.3 area 0
 network 10.100.130.0 0.0.0.255 area 0
 network 172.16.0.0 0.0.0.255 area 0
 network 192.168.235.0 0.0.0.255 area 0
exit
end
```

---

## Core Switch (`LAB_3850`) — Keychain, Transit & OSPF Delta

```cisco
configure terminal
key chain OSPF_KEYS
 key 1
  key-string 0 <secret key>
  cryptographic-algorithm md5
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
 area 0 authentication message-digest
 network 10.1.1.1 0.0.0.0 area 0
 network 10.1.20.0 0.0.0.255 area 0
 network 10.1.30.0 0.0.0.255 area 0
 network 10.100.129.0 0.0.0.3 area 0
 network 192.168.10.0 0.0.0.255 area 0
exit
end
```

## Verification Commands

There are `aliases` listed for each command. Paste them into `config mode` to activate.

```cisco
show key chain - alias exec skc show key chain
show ip ospf interface | i MD5|Key|Address|No - alias exec sospfm show ip ospf interface | i MD5|Key|Address|No
show ip ospf interface brief - alias exec sospfi show ip ospf interface brief
show ip ospf neighbor - alias exec sospfne show ip ospf neighbor
show ip route ospf - alias exec sospfr show ip route ospf
show ip ospf database router - alias exec sospfdb show ip ospf database router
write memory
```

---

## Verification Checklist

1. **Keychain & Algorithm:**

    ```cisco
    show key chain
    ```

    *Confirm `OSPF_KEYS` shows `key 1` with `cryptographic-algorithm: md5`. IOS 15.5 on the 2901 does not display the algorithm in `show key chain`; use `show run | section key chain` there.*

2. **Interface Authentication:**

    ```cisco
    show ip ospf interface | i MD5|Key|Address|No
    ```

    *Confirm every Area 0 interface shows `Sending SA: Key 1, Algorithm MD5 - key chain OSPF_KEYS` and only the transit ports send Hellos.*

3. **Adjacency & Routing Table:**

    ```cisco
    show ip ospf neighbor
    show ip route ospf
    ```

    *Confirm `FULL` neighbor state between `10.1.1.1` and `10.1.1.2` and expected OSPF prefixes in the routing table.*

4. **Check the OSPF Database:**

    ```cisco
    sospfdb self-originate - show db on the device it's run on
    sospfdb 10.1.1.1 - show db on 10.1.1.1
    sospfdb 10.1.1.2 - show db on 10.1.1.2
    ```

5. **Save Running Configuration:**

    ```cisco
    write memory
    ```

---

## Troubleshooting

!!! warning "show ip ospf commands hang for 20–40 seconds"
    `ip ospf name-lookup` makes `show ip ospf neighbor` and `show ip ospf database` resolve every router ID through DNS. If the name server is unreachable or has no PTR records, each lookup waits for a timeout. Remove it with `no ip ospf name-lookup`. This was a leftover on the 2901, which came out of storage with a previous customer's config. Run `write erase` on recycled hardware before staging it.

---

Notes:

- Active vs. Passive: Only Gi1/0/44 and Gi0/0 exchange OSPF Hellos (no passive-interface); all other OSPF interfaces stay passive under passive-interface default.

- Explicit Auth: Every listed interface/SVI/subinterface carries ip ospf authentication key-chain OSPF_KEYS alongside area 0 authentication message-digest.

- Possible improvements (not applied): `ip ospf network point-to-point` on both transit interfaces to skip the DR/BDR election, and `default-information originate` on the 3850 to replace the static default route on the 2901.
