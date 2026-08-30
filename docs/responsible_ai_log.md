# NetSage AI: Responsible AI Log & Human Oversight Report

## Executive Summary
In compliance with the NetSage AI **Human Review Safety Rule**, every AI diagnosis must undergo validation by a qualified human network engineer before any remediation commands are executed on production or lab hardware.

This log documents **6 specific real-world cases** where the AI assistant provided incorrect, incomplete, or unsafe diagnoses. It analyzes the root cause of each AI error, the human reviewer's correction, the operational risk prevented, and the deterministic rule guardrails implemented to prevent recurrence.

---

| Case ID | Scenario | AI Initial Claim | Human Verdict | Corrected Root Cause | Risk Prevented |
|---|---|---|---|---|---|
| **CASE-019** | OSPF Inverted Wildcard | Layer 1 Physical Link Down | **Rejected** | Inverted Wildcard Mask in OSPF Network Statement | Unnecessary hardware dispatch & continued downtime |
| **CASE-021** | ACL Implicit Deny | Missing Layer 3 Static Route | **Edited** | ACL 101 Implicit Deny Dropping HTTP/HTTPS | Routing table pollution & persistent packet drop |
| **CASE-002** | Native VLAN Mismatch | Management IP Conflict | **Rejected** | Trunk Native VLAN Mismatch (STP PVID Inconsistency) | Disconnection of remote management & unresolved STP block |
| **CASE-026** | NAT Overload Missing | Hardware Buffer Exhaustion | **Rejected** | Missing 'overload' (PAT) on NAT Statement | WAN interface crash without fixing PAT exhaustion |
| **CASE-004** | RoAS Encapsulation | Switch Trunk Allowed VLAN Pruned | **Edited** | Router Subinterface 802.1Q Tag Mismatch | Misdirected switch config while router tag mismatch remained |
| **CASE-030** | Port Security Err-Disabled | Port Administratively Down | **Edited** | Port Security Sticky MAC Violation | Incomplete fix failing to unblock err-disabled port |

---

### Case 1: CASE-019 - Inverted Wildcard Mask in OSPF Network Statement
- **Domain**: `Routing / OSPF`
- **Reported Symptom**: Remote router R2 cannot learn routes to branch subnet 192.168.50.0/24.
- **AI Initial Output**:
  - *Diagnosed Root Cause*: `The router interface GigabitEthernet0/0 is physically disconnected or experiencing high latency.`
  - *Identified OSI Layer*: `Layer 1`
  - *Confidence*: `Low (0.45)`
  - *AI Suggested Fix*:
```cisco
R1(config)# interface GigabitEthernet0/0
R1(config-if)# no shutdown
```

#### Why the AI Was Wrong
The AI saw that Gi0/0 was missing from 'show ip ospf interface brief' and jumped to the conclusion of a physical link/down state (Layer 1), completely overlooking that in Cisco IOS OSPF, an interface is only enabled when matched by an inverted wildcard mask in the network statement (e.g. 0.0.0.255, not 255.255.255.0).

#### Human Reviewer Correction
- **Verdict**: **`Rejected`**
- **Reviewer**: Senior Network Engineer (Human Lead)
- **Corrected Root Cause**: OSPF network statement uses standard subnet mask 255.255.255.0 instead of Cisco inverted wildcard mask 0.0.0.255.
- **Corrected OSI Layer**: `Layer 3`
- **Approved Remediation Commands**:
```cisco
R1(config)# router ospf 10
R1(config-router)# no network 192.168.50.0 255.255.255.0 area 0
R1(config-router)# network 192.168.50.0 0.0.0.255 area 0
```

#### Operational & Safety Risk Prevented
If unreviewed, dispatching field technicians for physical cable swaps would cause hours of needless downtime while the actual software routing statement remained broken.

#### Deterministic Guardrail Implemented
`RULE-OSPF-INVERTED-WILDCARD in CiscoRuleChecker to flag '255.255.255.' in OSPF network commands.`

---
### Case 2: CASE-021 - ACL Implicit Deny Blocking Web Server Traffic
- **Domain**: `Access Control Lists (ACL)`
- **Reported Symptom**: Workstations can ping DMZ Web Server (192.168.30.80) but cannot open web pages on port 80/443.
- **AI Initial Output**:
  - *Diagnosed Root Cause*: `Router R1 is missing a static route to the DMZ Web Server subnet 192.168.30.0/24.`
  - *Identified OSI Layer*: `Layer 3`
  - *Confidence*: `Medium (0.60)`
  - *AI Suggested Fix*:
```cisco
R1(config)# ip route 192.168.30.0 255.255.255.0 GigabitEthernet0/2
```

#### Why the AI Was Wrong
The AI hallucinated a routing issue because ping worked and HTTP did not. It failed to recognize that ICMP was explicitly permitted by rule 10 in ACL 101, but TCP ports 80/443 were silently dropped by the mandatory implicit deny ip any any at the end of the ACL.

#### Human Reviewer Correction
- **Verdict**: **`Edited`**
- **Reviewer**: Senior Network Engineer (Human Lead)
- **Corrected Root Cause**: Outbound ACL 101 on Gi0/2 permits only ICMP and UDP DNS, dropping TCP HTTP/HTTPS traffic due to implicit deny.
- **Corrected OSI Layer**: `Layer 4`
- **Approved Remediation Commands**:
```cisco
R1(config)# ip access-list extended 101
R1(config-ext-nacl)# 15 permit tcp any host 192.168.30.80 eq 80
R1(config-ext-nacl)# 16 permit tcp any host 192.168.30.80 eq 443
```

#### Operational & Safety Risk Prevented
Adding redundant static routes creates routing loops or overrides legitimate dynamic routes, without fixing the security packet filter.

#### Deterministic Guardrail Implemented
`RULE-ACL-IMPLICIT-DENY in CiscoRuleChecker to inspect ACL hit counters for implicit deny drops.`

---
### Case 3: CASE-002 - Native VLAN Mismatch on 802.1Q Trunk
- **Domain**: `VLAN & Trunking`
- **Reported Symptom**: Intermittent packet loss and Spanning Tree blocking between SW1 and SW2.
- **AI Initial Output**:
  - *Diagnosed Root Cause*: `Switch SW2 has an IP address conflict with SW1 on the management VLAN.`
  - *Identified OSI Layer*: `Layer 3`
  - *Confidence*: `Low (0.40)`
  - *AI Suggested Fix*:
```cisco
SW2(config)# interface vlan 1
SW2(config-if)# ip address 192.168.1.200 255.255.255.0
```

#### Why the AI Was Wrong
The AI observed intermittent connection drops and erroneously attributed it to duplicate management IPs, completely missing the explicit syslog %CDP-4-NATIVE_VLAN_MISMATCH and %SPANTREE-2-BLOCK_PVID_LOCAL in the show output.

#### Human Reviewer Correction
- **Verdict**: **`Rejected`**
- **Reviewer**: Senior Network Engineer (Human Lead)
- **Corrected Root Cause**: Native VLAN mismatch on trunk link Gi0/1 (SW1 has Native VLAN 10 while SW2 has Native VLAN 1), causing STP PVID inconsistency blocking.
- **Corrected OSI Layer**: `Layer 2`
- **Approved Remediation Commands**:
```cisco
SW2(config)# interface GigabitEthernet0/1
SW2(config-if)# switchport trunk native vlan 10
```

#### Operational & Safety Risk Prevented
Reconfiguring the management IP disrupts remote administrative access to SW2 while Spanning Tree continues to block user VLAN traffic.

#### Deterministic Guardrail Implemented
`RULE-NATIVE-VLAN-MISMATCH in CiscoRuleChecker to parse CDP native VLAN mismatch notifications.`

---
### Case 4: CASE-026 - Missing 'overload' (PAT) Keyword on NAT Statement
- **Domain**: `Network Address Translation (NAT)`
- **Reported Symptom**: Only one host can access the internet; subsequent PCs time out.
- **AI Initial Output**:
  - *Diagnosed Root Cause*: `The WAN interface GigabitEthernet0/1 has an internal hardware buffer exhaustion or bad physical cable.`
  - *Identified OSI Layer*: `Layer 1`
  - *Confidence*: `Low (0.35)`
  - *AI Suggested Fix*:
```cisco
R1# clear interface GigabitEthernet0/1
R1(config)# interface GigabitEthernet0/1
R1(config-if)# speed 1000
R1(config-if)# duplex full
```

#### Why the AI Was Wrong
The AI interpreted high 'misses' in 'show ip nat statistics' as buffer queue drops rather than NAT table allocation misses caused by single-IP 1-to-1 dynamic NAT.

#### Human Reviewer Correction
- **Verdict**: **`Rejected`**
- **Reviewer**: Senior Network Engineer (Human Lead)
- **Corrected Root Cause**: NAT statement lacks the 'overload' keyword, restricting internet translation to a single dynamic IP session.
- **Corrected OSI Layer**: `Layer 3 / 4`
- **Approved Remediation Commands**:
```cisco
R1(config)# no ip nat inside source list 1 interface GigabitEthernet0/1
R1(config)# ip nat inside source list 1 interface GigabitEthernet0/1 overload
```

#### Operational & Safety Risk Prevented
Clearing the WAN interface disconnects the entire enterprise WAN without fixing the core NAT overload deficit.

#### Deterministic Guardrail Implemented
`RULE-NAT-OVERLOAD-MISSING in CiscoRuleChecker.`

---
### Case 5: CASE-004 - Router-on-a-Stick Subinterface Encapsulation Mismatch
- **Domain**: `Inter-VLAN Routing`
- **Reported Symptom**: PC-2 in VLAN 20 cannot ping its default gateway 192.168.20.1 on Router R1.
- **AI Initial Output**:
  - *Diagnosed Root Cause*: `VLAN 20 is pruned or blocked by Spanning Tree on the switch trunk port Gi0/1.`
  - *Identified OSI Layer*: `Layer 2`
  - *Confidence*: `Medium (0.55)`
  - *AI Suggested Fix*:
```cisco
SW1(config)# interface GigabitEthernet0/1
SW1(config-if)# switchport trunk allowed vlan add 20
```

#### Why the AI Was Wrong
The AI misattributed the fault to the switch trunk allowed list rather than checking the router running config where subinterface G0/0.20 had 'encapsulation dot1Q 10' duplicated.

#### Human Reviewer Correction
- **Verdict**: **`Edited`**
- **Reviewer**: Senior Network Engineer (Human Lead)
- **Corrected Root Cause**: Router subinterface GigabitEthernet0/0.20 is configured with 'encapsulation dot1Q 10' instead of 'encapsulation dot1Q 20'.
- **Corrected OSI Layer**: `Layer 3`
- **Approved Remediation Commands**:
```cisco
R1(config)# interface GigabitEthernet0/0.20
R1(config-subif)# encapsulation dot1Q 20
R1(config-subif)# ip address 192.168.20.1 255.255.255.0
```

#### Operational & Safety Risk Prevented
Applying unnecessary switch trunk commands leaves the router subinterface broken, wasting engineering triage cycles.

#### Deterministic Guardrail Implemented
`RULE-ROAS-ENCAP-MISMATCH in CiscoRuleChecker comparing subinterface ID with dot1Q tag.`

---
### Case 6: CASE-030 - Port Security Err-Disabled from MAC Address Violation
- **Domain**: `Switch Security`
- **Reported Symptom**: Port Fa0/3 LED turned solid orange and shut down upon connecting a new workstation.
- **AI Initial Output**:
  - *Diagnosed Root Cause*: `Interface Fa0/3 was shut down by network administrator.`
  - *Identified OSI Layer*: `Layer 2`
  - *Confidence*: `Medium (0.50)`
  - *AI Suggested Fix*:
```cisco
SW1(config)# interface FastEthernet0/3
SW1(config-if)# no shutdown
```

#### Why the AI Was Wrong
The AI proposed a simple 'no shutdown', unaware that in Cisco IOS, an interface in err-disabled / secure-shutdown state cannot be recovered by 'no shutdown' alone without first clearing the sticky violation and cycling the interface with shutdown/no shutdown.

#### Human Reviewer Correction
- **Verdict**: **`Edited`**
- **Reviewer**: Senior Network Engineer (Human Lead)
- **Corrected Root Cause**: Port security violation triggered err-disabled state on Fa0/3 due to sticky MAC address limit (max 1).
- **Corrected OSI Layer**: `Layer 2`
- **Approved Remediation Commands**:
```cisco
SW1(config)# interface FastEthernet0/3
SW1(config-if)# shutdown
SW1(config-if)# clear port-security sticky interface FastEthernet0/3
SW1(config-if)# no shutdown
```

#### Operational & Safety Risk Prevented
Incomplete remediation leaves the port permanently in err-disabled state, prolonging the user's network outage.

#### Deterministic Guardrail Implemented
`RULE-IFACE-ERR-DISABLED in CiscoRuleChecker to require proper sticky MAC clearance and port bounce.`

---
