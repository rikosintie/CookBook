# Cisco IOS XE Aliases

You can create custom aliases for commands that you run over and over. It's similar to creating aliases on BASH/ZSH under Mac/Linux except that you can't put a `$1` or `$2` to pass arguments. It's a good idea to come up with a naming convention for the aliases. I start aliases with:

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
Type - sa - to see a list of configured aliases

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

## Ordering Aliases

Having the aliases sorted alphabetically makes them a lot easier to use. Cisco displays aliases by the order entered, not alphabetically. Since you create aliases on the fly, they are not in alphabetical order. The only way to order the after the fact is to delete and re-enter them. You do that a couple ways:

- do `show run | i alias`. then copy and paste into Excel, remove all delimiters when it opens the import dialog, then `sort` ascending, add `no`, etc.
- Run the function below. It only works on Mac/Linux even if you installed `core-utils`.
- Run the Windows specific code after the Mac/Linux version

---

**As always do a write memory and create a backup before running commands that delete things!!**

---

### A Mac/Linux one shot

Paste this into the terminal. Change the `username` and `ip address` to match your environment.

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

alias exec boff event manager run BEACON-OFF
alias exec bon event manager run BEACON-ON
alias exec cdhcpd clear ip dhcp snooping database statistics
alias exec cdhcps clear ip dhcp snooping statistics
alias exec cic clear counters
alias exec dai show ip arp inspection
alias exec daiacl show arp access-list STATIC_HOSTS
alias exec daii show ip arp inspection interfaces
alias exec dail show ip arp inspection log
alias exec dais show ip arp inspection statistics
alias exec daisys show logging | include DAI
alias exec daiv show ip arp inspection statistics vlan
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

Copy the output, paste into config mode and do a writer mem.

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

That is much better, pasting that code and running it from the cli leaves all of it in your history. You end up with:

```
9996  ssh mhubbard@192.168.10.253 "show aliases" | awk '\n  /^Exec mode aliases:/ { header = $0; next }\n  $1 ~ /^(h|lo|no|p|r|s|u|un|w)$/ { next }\n  NF >= 2 {\n    lines[++n] = $0\n  }\n  END {\n    if (header != "") print header\n    for (i = 1; i <= n; i++) {\n      for (j = i + 1; j <= n; j++) {\n        split(lines[i], a, /[[:space:]]+/)\n        split(lines[j], b, /[[:space:]]+/)\n        if (a[1] > b[1]) {\n          tmp = lines[i]\n          lines[i] = lines[j]\n          lines[j] = tmp\n        }\n      }\n    }\n    prev = ""\n    for (i = 1; i <= n; i++) {\n      split(lines[i], f, /[[:space:]]+/)\n      ch = substr(f[1], 1, 1)\n      if (prev != "" && ch != prev) print "------Next Group------"\n      prev = ch\n      print lines[i]\n    }\n  }\n'
 10000  cisco-alias
```

As you can see, line 9996 is a mess. If you do that over and over your history will huge.

### Examples

- cisco-alias ! Pulls from 192.168.10.253
- cisco-alias 10.100.130.200 ! pulls from 10.100.130.200



ssh mhubbard@192.168.10.253 "show aliases" | awk -f C:\tools\cisco-alias.awk



## Ping IPv6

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

*************************************************************
^```
