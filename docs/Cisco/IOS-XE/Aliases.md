# Create custom aliases

You can create custom aliases for commands that you run over and over. It's similar to creating aliases on BASH/ZSH under Mac/Linux except that you can't put a `$1` or `$2` to pass arguments. However, an alias like `alias exec sri show run interface` will display the running config for g1/0/1 if you type:

```
sri g1/0/1
Building configuration...

Current configuration : 411 bytes
!
interface GigabitEthernet1/0/1
 description < Office Ubiquiti >
 switchport trunk native vlan 10
 switchport trunk allowed vlan 10,30,60
 switchport mode trunk
 device-tracking attach-policy DT-NOTRACK
 ip arp inspection trust
 ipv6 nd raguard attach-policy HOST_POLICY
 storm-control broadcast level 1.00 0.50
 storm-control multicast level 1.00 0.50
 ip nbar protocol-discovery
 ip dhcp snooping trust
end
```

or

```
LAB_3850#show run interface lo0                  
Building configuration...

Current configuration : 90 bytes
!
interface Loopback0
 description Always-up
 ip address 10.10.10.10 255.255.255.255
end
```

That allows you to create aliases that accept run time inputs.

Another example is `alias exec cic clear counter` to clear interface counters. If you run:

```
cic
Clear "show interface" counters on all interfaces [confirm]
```

It clears all interface counters. But if you run:

```
LAB_3850#cic g1/0/1
Clear "show interface" counters on this interface [confirm]
```

It only clears the counters on interface g1/0/1

---

## Naming aliases

It's a good idea to come up with a naming convention for the aliases. I start aliases with:

 - c for clear
 - dai for Dynamic Arp Inspection
 - e for error display
 - p for Ping
 - s for show commands.

Since most customers aren't familiar with aliases I add the them to `exec` banner:

```
no banner exec
banner exec ^
*************************************************************

     Switch Name: LAB_3850
     Description: WS-C3850-48U for core routing
 System serial #: FOC2134U1778

------------------------
Type - sa - to see a list of configured exec mode aliases

  bon / boff  - LED beacon on / off
  cdhcpd      - clear DHCP snooping database statistics
  cdhcps      - clear DHCP snooping statistics
  cic         - clear counters (all, or pass interface e.g. cic g1/0/1)
  dai*        - ARP inspection aliases
  errd        - err-disabled interfaces
  pgw / pgwv  - ping gateway / voice gateway
  s*          - show aliases
```

Typing `sa` prints out:

```
LAB_3850#sa
Exec mode aliases:
  h                     help
  lo                    logout
  p                     ping
  r                     resume
  s                     show
  u                     undebug
  un                    undebug
  w                     where
  boff                  event manager run BEACON-OFF
  bon                   event manager run BEACON-ON
  cic                   clear counters 
  cdhcps                clear ip dhcp snooping statistics
  cdhcpd                clear ip dhcp snooping database statistic
  .
  .
  .
  tlen                  terminal length
```

## Creating IOS_XE aliases

The XE platform supports exec mode aliases and config mode aliases.

Common alias Mode Keywords

- exec — Active in user EXEC (>) and privileged EXEC (#) modes (for show, clear, ping, reload, etc.).
- configure — Active in global configuration mode ((config)#). Any EXEC-level command you expand here needs do in front of it (for example, alias configure dw do write).
- interface — Active in interface configuration mode ((config-if)#) (for shortcuts to interface subcommands like switchport or ip address).
-Other configuration submodes — Depending on your IOS-XE image and feature set, you can also bind aliases to specific submodes such as line, router, route-map, policy-map, class-map, ip-access-list, and others.

All aliases use the format `alias <mode> <name> <command>`.

### exec mode aliases

For example:

```
alias exec sdhcp show ip dhcp snooping
```

To use it 

```
LAB_3850#sdhcpb
MacAddress          IpAddress        Lease(sec)  Type           VLAN  Interface
------------------  ---------------  ----------  -------------  ----  --------------------
DC:56:E7:49:61:D3   192.168.10.142   23657       dhcp-snooping   10    GigabitEthernet1/0/41
9C:8C:D8:C9:17:AE   192.168.10.144   27880       dhcp-snooping   10    GigabitEthernet1/0/45
00:9D:6B:A0:45:28   192.168.10.105   15045       dhcp-snooping   10    GigabitEthernet1/0/45
9C:DA:A8:DA:6C:29   192.168.10.137   26196       dhcp-snooping   10    GigabitEthernet1/0/45
2A:38:72:30:E7:AE   192.168.10.113   28706       dhcp-snooping   10    GigabitEthernet1/0/23
68:54:5A:71:04:3A   192.168.10.149   12382       dhcp-snooping   10    GigabitEthernet1/0/45
3E:EF:41:6D:0E:FF   192.168.10.114   28761       dhcp-snooping   10    GigabitEthernet1/0/45
B0:3F:64:C5:C6:53   192.168.10.127   16942       dhcp-snooping   10    GigabitEthernet1/0/45
F8:30:02:36:A6:09   192.168.10.107   19798       dhcp-snooping   10    GigabitEthernet1/0/45
96:DD:21:7A:29:69   192.168.10.123   23089       dhcp-snooping   10    GigabitEthernet1/0/45
64:52:99:69:FD:20   192.168.10.13    28343       dhcp-snooping   10    GigabitEthernet1/0/4
A4:30:7A:89:75:E4   192.168.10.129   27808       dhcp-snooping   10    GigabitEthernet1/0/45
88:A2:9E:43:4D:DE   192.168.10.141   28689       dhcp-snooping   10    GigabitEthernet1/0/9
88:A2:9E:43:4D:DF   192.168.10.122   28688       dhcp-snooping   10    GigabitEthernet1/0/45
28:D0:EA:93:2A:42   192.168.10.143   15382       dhcp-snooping   10    GigabitEthernet1/0/45
24:28:FD:28:AE:26   192.168.10.139   24870       dhcp-snooping   10    GigabitEthernet1/0/5
C0:6C:0C:32:9D:E0   192.168.10.138   21547       dhcp-snooping   10    GigabitEthernet1/0/45
BC:9F:E4:C3:42:CA   192.168.10.133   24404       dhcp-snooping   10    GigabitEthernet1/0/23
DE:5F:2D:7E:72:9D   192.168.10.136   28172       dhcp-snooping   10    GigabitEthernet1/0/23
1E:CE:F2:D3:D7:7F   192.168.10.151   3348        dhcp-snooping   10    GigabitEthernet1/0/45
AC:E0:10:EE:58:02   192.168.10.148   20830       dhcp-snooping   10    GigabitEthernet1/0/45
Total number of bindings: 21
```

### do mode

```
LAB_3850#conf t
Enter configuration commands, one per line.  End with CNTL/Z.
LAB_3850(config)#alias configure dw do write
LAB_3850(config)#dw
Building configuration...
[OK]
```

### Interface mode

```
LAB_3850(config)#alias interface scont storm-control broadcast level 1.00 0.50
```

```
LAB_3850(config)#int g1/0/11
LAB_3850(config-if)#scont
LAB_3850(config-if)#end

LAB_3850(config-if)#do sh run int g1/0/11
Building configuration...

Current configuration : 150 bytes
!
interface GigabitEthernet1/0/11
 switchport access vlan 10
 ipv6 nd raguard attach-policy HOST_POLICY
 storm-control multicast level 1.00 0.50

LAB_3850(config)#int g1/0/11
LAB_3850(config-if)#scont
LAB_3850(config-if)#end
LAB_3850#sri g1/0/11
Building configuration...

Current configuration : 191 bytes
!
interface GigabitEthernet1/0/11
 switchport access vlan 10
 ipv6 nd raguard attach-policy HOST_POLICY
 storm-control broadcast level 1.00 0.50
 storm-control multicast level 1.00 0.50
end
```

## My aliases

Every environment is different. You will need to create aliases for your environment. Here are the aliases I have on a small network that is L2 only, a firewall does the routing. I need more security focused aliases for this network - `dhcp snooping`, `arp inspection`, etc. In a larger environment you will probably need aliases for routing protocols, AAA, etc.

```
alias exec boff event manager run BEACON-OFF
alias exec bon event manager run BEACON-ON
alias exec cdhcpd clear ip dhcp snooping database statistics
alias exec cdhcps clear ip dhcp snooping statistics
alias exec cic clear counters
alias exec conft configure terminal
alias exec dai show ip arp inspection
alias exec daiacl show arp access-list STATIC_HOSTS
alias exec daii show ip arp inspection interfaces
alias exec dail show ip arp inspection log
alias exec dais show ip arp inspection statistics
alias exec daisys show logging | include DAI
alias exec daiv show ip arp inspection statistics vlan
alias configure dw do write
alias exec errd show interfaces status err-disabled
alias exec pgw ping 10.100.130.253
alias exec pgwv ping 172.168.1.253
alias exec ping6multi ping ipv6 ff02::1
alias exec sa show aliases
alias exec scdp show cdp neighbors
alias exec sdhcp show ip dhcp snooping
alias exec sdhcpb sh ip dhcp snooping binding
alias exec sdhcps sh ip dhcp snooping statistic
alias exec sdiff show archive config differences
alias exec sgw show run | i default-gateway
alias exec shoretel show int des | i < Shoretel
alias exec sid show interface description
alias exec sie show interfaces counters errors
alias exec sii show ip interface brief | e una
alias exec sis show interfaces status | include
alias exec slldp show lldp neighbors
alias exec smac show mac address-table
alias exec smaci show mac address-table interface
alias exec sntp show ntp associations
alias exec spoe show power inline | i on
alias exec sps show port-security
alias exec spsa show port-security address
alias exec sr show run
alias exec sri show run interface
alias exec ssec show logging | include ERR_DISABLE|PSECURE|DAI|STORM|BPDUGUARD|DHCP_SNOOPING|LOOPGUARD|ROOTGUARD
alias exec sstorm show storm-control
alias exec stp show spanning-tree summary
alias exec stpr show spanning-tree root
alias exec strunk show interfaces trunk
alias exec svlan show vlan brief
alias exec tlen terminal length
```

---

**Note: bon/boff also requires an EEM script**

Not all Cisco IOS-XE switches have a beacon LED. My `WS-C3850-48U` doesn't

```
event manager applet BEACON-ON
 event none
 action 1.0 if $_none_argc eq "0"
 action 1.1  set sw "1"
 action 1.2 else
 action 1.3  set sw "$_none_arg1"
 action 1.4 end
 action 2.0 cli command "enable"
 action 2.1 cli command "conf t"
 action 2.2 cli command "hw-module beacon on switch $sw"
event manager applet BEACON-OFF
 event none
 action 1.0 if $_none_argc eq "0"
 action 1.1  set sw "1"
 action 1.2 else
 action 1.3  set sw "$_none_arg1"
 action 1.4 end
 action 2.0 cli command "enable"
 action 2.1 cli command "conf t"
 action 2.2 cli command "hw-module beacon off switch $sw"
```

## Ordering Aliases

Having the aliases sorted alphabetically makes them a lot easier to use. Cisco displays aliases by the order entered, not alphabetically. Since you create aliases on the fly, they are not in alphabetical order. The only way to reorder after the fact is to delete and re-enter them. You do that a couple ways:

- do `show run | i alias`. then copy and paste into Excel, remove all delimiters when it opens the import dialog, then `sort` ascending, add `no`, etc.
- Run the function below. It only works on Mac/Linux even if you installed `core-utils` on Windows 11.
- Run the Windows specific code after the Mac/Linux version

---

**As always do a write memory and create a backup before running commands that delete things!!**

---

### A Mac/Linux one-shot

Paste this into the terminal. Change the `username` and `ip address` to match your environment. 

**NOTE:** This adds all of the code to your `history` file. It's cleaner to use the function presented after the code block.

```
ssh mhubbard@192.168.10.253 "show aliases" | awk '
  /^Exec mode aliases:/ { in_aliases = 1; next }
  /^[A-Za-z].*aliases:/ { in_aliases = 0; next }
  !in_aliases { next }
  /^[[:space:]]*$/ { next }
  $1 ~ /^(h|lo|no|p|r|s|u|un|w)$/ { next }
  NF >= 2 {
    line = $0
    gsub(/^[[:space:]]+|[[:space:]]+$/, "", line)
    gsub(/[[:space:]]+/, " ", line)
    alias_name = $1
    rest = substr(line, length(alias_name) + 2)
    cmd[alias_name] = rest
    keys[++n] = alias_name
  }
  END {
    for (i = 1; i <= n; i++) {
      for (j = i + 1; j <= n; j++) {
        if (keys[i] > keys[j]) {
          tmp = keys[i]
          keys[i] = keys[j]
          keys[j] = tmp
        }
      }
    }

    for (i = 1; i <= n; i++) {
      k = keys[i]
      print "no alias exec " k " " cmd[k]
    }
    print ""
    for (i = 1; i <= n; i++) {
      k = keys[i]
      print "alias exec " k " " cmd[k]
    }
  }
'
```

### The ouptut

The output is truncated for brevity!

```
no alias exec boff event manager run BEACON-OFF
no alias exec bon event manager run BEACON-ON
no alias exec cdhcpd clear ip dhcp snooping database statistics
no alias exec cdhcps clear ip dhcp snooping statistics
no alias exec cic clear counters
no alias exec dai show ip arp inspection
no alias exec daiacl show arp access-list STATIC_HOSTS
no alias exec daii show ip arp inspection interfaces
no alias exec dail show ip arp inspection log
no alias exec dais show ip arp inspection statistics
no alias exec daisys show logging | include DAI
no alias exec daiv show ip arp inspection statistics vlan
no alias exec errd show interfaces status err-disabled
no alias exec pgw ping 10.100.130.253
no alias exec pgwv ping 172.168.1.253
no alias exec ping6multi ping ipv6 ff02::1
no alias exec sa show aliases
no alias exec svlan show vlan brief
no alias exec tlen terminal length
no alias exec conft configure terminal
no alias configure dw do write

alias exec boff event manager run BEACON-OFF
alias exec bon event manager run BEACON-ON
alias exec cdhcpd clear ip dhcp snooping database statistics
alias exec cdhcps clear ip dhcp snooping statistics
alias exec cic clear counters
alias exec conft configure terminal
alias exec dai show ip arp inspection
alias exec daiacl show arp access-list STATIC_HOSTS
alias exec daii show ip arp inspection interfaces
alias exec dail show ip arp inspection log
alias exec dais show ip arp inspection statistics
alias exec daisys show logging | include DAI
alias exec daiv show ip arp inspection statistics vlan
alias configure dw do write
alias exec errd show interfaces status err-disabled
alias exec pgw ping 10.100.130.253
alias exec pgwv ping 172.168.1.253
alias exec ping6multi ping ipv6 ff02::1
alias exec sa show aliases
alias exec scdp show cdp neighbors
alias exec sdhcp show ip dhcp snooping
alias exec sdhcpb sh ip dhcp snooping binding
alias exec svlan show vlan brief
alias exec tlen terminal length
```

Copy the output, paste into config mode and do a write mem.

## Create a function in zsh

I use zsh on Mac/Linux and have all of my custom functions in `/home/mhubbard/.oh-my-zsh/custom/my-aliases.zsh`. If you want to do that, just paste this into the file. Or into `~/.zshrc` if you don't have a custom aliases file.

```
cisco-alias() {
  local target="${1:-192.168.10.253}"
  local user="${2:-mhubbard}"

  ssh "${user}@${target}" "show aliases" | awk '
    /^Exec mode aliases:/ { in_aliases = 1; next }
    /^[A-Za-z].*aliases:/ { in_aliases = 0; next }
    !in_aliases { next }
    /^[[:space:]]*$/ { next }
    $1 ~ /^(h|lo|no|p|r|s|u|un|w)$/ { next }
    NF >= 2 {
      line = $0
      gsub(/^[[:space:]]+|[[:space:]]+$/, "", line)
      gsub(/[[:space:]]+/, " ", line)
      alias_name = $1
      rest = substr(line, length(alias_name) + 2)
      cmd[alias_name] = rest
      keys[++n] = alias_name
    }
    END {
      for (i = 1; i <= n; i++) {
        for (j = i + 1; j <= n; j++) {
          if (keys[i] > keys[j]) {
            tmp = keys[i]
            keys[i] = keys[j]
            keys[j] = tmp
          }
        }
      }

      for (i = 1; i <= n; i++) {
        k = keys[i]
        print "no alias exec " k " " cmd[k]
      }
      print ""
      for (i = 1; i <= n; i++) {
        k = keys[i]
        print "alias exec " k " " cmd[k]
      }
    }
  '
}
```
Then run `source ~/.zshrc` to reload

Creating the function is much better, pasting that code and running it from the cli leaves all of it in your history. You end up with:

```
9996  ssh mhubbard@192.168.10.253 "show aliases" | awk '\n  /^Exec mode aliases:/ { header = $0; next }\n  $1 ~ /^(h|lo|no|p|r|s|u|un|w)$/ { next }\n  NF >= 2 {\n    lines[++n] = $0\n  }\n  END {\n    if (header != "") print header\n    for (i = 1; i <= n; i++) {\n      for (j = i + 1; j <= n; j++) {\n        split(lines[i], a, /[[:space:]]+/)\n        split(lines[j], b, /[[:space:]]+/)\n        if (a[1] > b[1]) {\n          tmp = lines[i]\n          lines[i] = lines[j]\n          lines[j] = tmp\n        }\n      }\n    }\n    prev = ""\n    for (i = 1; i <= n; i++) {\n      split(lines[i], f, /[[:space:]]+/)\n      ch = substr(f[1], 1, 1)\n      if (prev != "" && ch != prev) print "------Next Group------"\n      prev = ch\n      print lines[i]\n    }\n  }\n'
 10000  cisco-alias
```

As you can see, line 9996 is a mess. If you do that over and over your history will be huge.

### Examples

- cisco-alias ! Pulls from 192.168.10.253
- cisco-alias 10.100.130.200 ! pulls from 10.100.130.200

## Windows

I use PowerShell on Windows since it doesn't have `awk` even if `core-utils‘ is installed

#### PowerShell Code

Save this as `cisco-alias.ps1` in your tools folder:

```
function Get-IosNoAliases {
  [CmdletBinding()]
  param(
    [Parameter(Position = 0)]
    [string]$ip = '192.168.10.253',

    [Parameter(Position = 1)]
    [string]$user = $env:USERNAME,

    [string]$InputFile,

    [string]$OutFile
  )

  if ($InputFile) {
    $rawLines = Get-Content -Path $InputFile -ErrorAction Stop
  }
  else {
    $rawLines = ssh.exe "$user@$ip" "show running-config | include ^alias" 2>&1
  }

  $textLines = @($rawLines | ForEach-Object { "$_" } | Where-Object { $_.Trim() -ne '' })
  if (-not $textLines -or ($textLines -match '^%\s*(Invalid input|Authorization failed)')) {
    Write-Warning @"
- Command failed or returned no aliases on $ip.
- Check for conflicting aliases like 'alias exec show interfaces counters errors' or the user's privilege level.
- If an alias name is 'show' by mistake the whole command fails.
"@
    return
  }

  $parsed = $textLines |
    ForEach-Object { $_.Trim() } |
    Where-Object { $_ -match '^alias\s+(\S+)\s+(\S+)\s+(.+)$' } |
    ForEach-Object {
      [PSCustomObject]@{
        Name     = $Matches[2]
        Mode     = $Matches[1]
        Original = $_
        NoCmd    = "no $_"
      }
    } |
    Sort-Object -Property Name, Mode

  $noList     = @($parsed.NoCmd)
  $sortedList = @($parsed.Original)

  if ($OutFile) {
    @($noList; ''; $sortedList) | Set-Content -Path $OutFile
  }

  $noList
  ''
  $sortedList
}

Get-IosNoAliases @args
```
---

Examples

**Default switch (192.168.10.253) and default username ($env:USERNAME)**

```
.\cisco-alias.ps1
```

**Positional IP only**

```
.\cisco-alias.ps1 192.168.10.254
```

**Named IP and username**

```
.\cisco-alias.ps1 -ip 192.168.10.254 -user admin
```
---

### SSH issues

Windows 11 uses modern ciphers by default. If you are connecting to an older switch you will probably receive the following message:

```
PS C:\Users\mhubbard.PU\Documents\04_tools> .\Cisco-alias.ps1
Unable to negotiate with 192.168.10.253 port 22: no matching key exchange method found. Their offer: diffie-hellman-group14-sha1
```

Windows OpenSSH stores the per-user SSH client config at 

```
$env:USERPROFILE\.ssh\config 
```

C:\Users\mhubbard.PU\.ssh\config in my case. 

#### Add Legacy ciphers to the User SSH Config

1. Ensure .ssh and config Exist

**Verification:**

```
PS C:\Users\mhubbard.PU\Documents\04_tools>  Test-Path "$env:USERPROFILE\.ssh\config"
True
```

If you receive false, create the ssh directory and config file:

```
$sshDir = "$env:USERPROFILE\.ssh"
$sshCfg = "$sshDir\config"
if (-not (Test-Path $sshDir)) { New-Item -Path $sshDir -ItemType Directory -Force | Out-Null }
if (-not (Test-Path $sshCfg)) { New-Item -Path $sshCfg -ItemType File -Force | Out-Null }
```

#### Add the ciphers

You can add just one host by replacing 192.168.* with an ip address. Since I'm at many customers I will add all three `RFC1918` blocks

```
Add-Content -Path "$env:USERPROFILE\.ssh\config" -Value @"

Host 192.168.*
KexAlgorithms +diffie-hellman-group14-sha1,diffie-hellman-group1-sha1,diffie-hellman-group-exchange-sha1
HostKeyAlgorithms +ssh-rsa,ssh-dss
PubkeyAcceptedAlgorithms +ssh-rsa,ssh-dss
Ciphers +aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc
"@

Add-Content -Path "$env:USERPROFILE\.ssh\config" -Value @"

Host 10.*
KexAlgorithms +diffie-hellman-group14-sha1,diffie-hellman-group1-sha1,diffie-hellman-group-exchange-sha1
HostKeyAlgorithms +ssh-rsa,ssh-dss
PubkeyAcceptedAlgorithms +ssh-rsa,ssh-dss
Ciphers +aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc
"@

Add-Content -Path "$env:USERPROFILE\.ssh\config" -Value @"

Host 172.*
KexAlgorithms +diffie-hellman-group14-sha1,diffie-hellman-group1-sha1,diffie-hellman-group-exchange-sha1
HostKeyAlgorithms +ssh-rsa,ssh-dss
PubkeyAcceptedAlgorithms +ssh-rsa,ssh-dss
Ciphers +aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc
"@
```

Display the config file:

```
Get-Content "$env:USERPROFILE\.ssh\config" 

Host 10.*
KexAlgorithms +diffie-hellman-group14-sha1,diffie-hellman-group1-sha1,diffie-hellman-group-exchange-sha1
HostKeyAlgorithms +ssh-rsa,ssh-dss
PubkeyAcceptedAlgorithms +ssh-rsa,ssh-dss
Ciphers +aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc

Host 172.*
KexAlgorithms +diffie-hellman-group14-sha1,diffie-hellman-group1-sha1,diffie-hellman-group-exchange-sha1
HostKeyAlgorithms +ssh-rsa,ssh-dss
PubkeyAcceptedAlgorithms +ssh-rsa,ssh-dss
Ciphers +aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc

Host 192.168.*
KexAlgorithms +diffie-hellman-group14-sha1,diffie-hellman-group1-sha1,diffie-hellman-group-exchange-sha1
HostKeyAlgorithms +ssh-rsa,ssh-dss
PubkeyAcceptedAlgorithms +ssh-rsa,ssh-dss
Ciphers +aes128-cbc,aes192-cbc,aes256-cbc,3des-cbc
```

## IPv6

Even if you don't use IPv6 on your network Windows, Mac, Linux create link local IPv6 addresses. Here are some aliases to help you find what is on the network.

| Address | Group / Purpose | What Discovery It Helps With |
| --- | --- | --- |
| `ff02::1` | All ipv6 nodes | Closest equivalent to an IPv4 broadcast ping; reveals active ipv6-enabled hosts and interfaces on the link. |
| `ff02::2` | All ipv6 routers | Identifies routers and L3 switches with ipv6 unicast routing enabled on the local segment. |
| `ff02::5` / `ff02::6` | OSPFv3 routers (All SPF / All DR) | Confirms OSPFv3 neighbor reachability and designated router presence on the segment. |
| `ff02::9` | RIPng routers | Checks for RIPng routing peers on the segment. |
| `ff02::a` | EIGRPv6 routers | Finds active EIGRP ipv6 peers on the link. |
| `ff02::d` | PIM routers | Detects multicast routing neighbors running PIM. |
| `ff02::12` | VRRP | Identifies active VRRP ipv6 gateway redundancy routers on the segment. |
| `ff02::16` | All MLDv2-capable routers | Confirms which routers or snooping queriers are listening for MLDv2 multicast group reports. |
| `ff02::fb` | mDNS | Discovers local Bonjour/Avahi responders on the segment. |
| `ff02::1:2` | DHCPv6 relays and servers | Tests whether DHCPv6 servers or relay agents are listening on the link. |
| `ff02::1:3` | LLMNR | Identifies Windows and local hosts responding to Link-Local Multicast Name Resolution. |

### Practical IOS XE Caveats

* Specify the outgoing interface: On IOS XE, link-local multicast pings require an interface or zone argument (for example, `ping ipv6 ff02::1 GigabitEthernet1/0/1`) so the router knows which link to send the packet out of.
* ICMPv6 echo replies are optional: Many hosts, printers, cameras, or firewalls drop or rate-limit ICMPv6 echo requests to multicast addresses, so `ff02::1` often gives you a partial picture rather than an exact inventory.
* Check the Neighbor Discovery cache afterward: Even when a device does not answer an echo request, multicast traffic and neighbor solicitations populate the table; run `show ipv6 neighbors` on the IOS XE device to inspect the link-local addresses and MACs learned on that interface.
* Watch MLD snooping on switches: If MLD snooping is active on the Vlan, multicast groups with no active listeners or queriers can be pruned, which can hide non-flooded groups on switch ports.

For active discovery on a subnet or Vlan, stick to addresses and protocols that actually respond or leave clear footprints:

- ff02::1 (All ipv6 nodes): Best general multicast ping for hosts whose stacks are willing to reply to link-local echo requests.
- ff02::2 (All ipv6 routers): Best for spotting routers and L3 switches routing ipv6 on the link.
- Routing/protocol groups (ff02::5 / ff02::6, ff02::9, ff02::a, ff02::d): Useful when looking for specific routing or multicast peers rather than general hosts.
- Neighbor Discovery & DHCP tables (show ipv6 neighbors / show ipv6 dhcp binding): Much more reliable for discovery than pinging ff02::1:2, since active clients and DHCPv6 exchanges show up in neighbor/lease state even when ICMPv6 multicast ping is ignored.

```
LAB_3850#ping6multi
Output Interface: vlan10
Type escape sequence to abort.
Sending 5, 100-byte ICMP Echos to FF02::1, timeout is 2 seconds:
Packet sent with a source address of FE80::FA7B:20FF:FE34:A3C6%Vlan10

Reply to request 0 received from FE80::8AA2:9EFF:FE43:4DDE, 4 ms
Reply to request 0 received from FE80::1E69:7AFF:FEA6:F970, 4 ms
Reply to request 0 received from FE80::20C:29FF:FEE0:A4DB, 4 ms
Reply to request 0 received from FE80::42F:FC33:55B8:9CA1, 4 ms
Reply to request 0 received from FE80::2628:FDFF:FE28:AE26, 4 ms
Reply to request 0 received from FE80::9AF2:B3FF:FEFE:8880, 49 ms
Reply to request 0 received from FE80::82BE:AFFF:FEE1:CBF5, 49 ms
Reply to request 0 received from FE80::82BE:AFFF:FEE1:CBF5, 49 ms
Reply to request 0 received from FE80::E630:22FF:FE24:2D2A, 49 ms
Reply to request 0 received from FE80::E630:22FF:FE24:2D2A, 49 ms
```
