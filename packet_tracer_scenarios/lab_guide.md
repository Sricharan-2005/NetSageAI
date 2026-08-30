# Cisco Packet Tracer Lab 01 Guide: End-to-End NetSage AI Diagnostic Walkthrough

This guide provides a reproducible, step-by-step lab demonstration for Cisco Packet Tracer.

## 1. Network Topology
```
[ PC-1: 192.168.10.50/24 ] --- (Fa0/1) [ SW1 ] (Gi0/1) === 802.1Q === (Gi0/0) [ Router R1 ] (Gi0/1) --- [ ISP / Internet ]
[ PC-2: 192.168.20.50/24 ] --- (Fa0/2) [     ]                                                    (203.0.113.1)
```

---

## 2. Broken State Symptoms & Triage
1. **PC-1 (Sales)**: Cannot ping Default Gateway `192.168.10.1`. Interface `Fa0/1` shows `inactive` in `show interfaces status`.
2. **PC-2 (Engineering)**: Cannot ping Default Gateway `192.168.20.1`.
3. **External Internet Access**: Pings from all PCs to ISP `203.0.113.1` fail completely.

---

## 3. Step-by-Step NetSage AI Diagnosis & Review

### Step 1: Run Show Commands & Ingest
Paste outputs from `SW1# show vlan brief`, `SW1# show interfaces trunk`, `R1# show ip int brief`, `R1# show running-config`, and `R1# show ip route` into NetSage AI.

### Step 2: Deterministic Rule Checker Findings
- `[RULE-VLAN-MISSING-DB]`: VLAN 10 missing in switch database.
- `[RULE-ROAS-ENCAP-MISMATCH]`: Subinterface G0/0.20 has tag `10` instead of `20`.
- `[RULE-NAT-INSIDE-MISSING]`: `ip nat inside` missing on router LAN subinterfaces.
- `[RULE-MISSING-DEFAULT-ROUTE]`: Gateway of last resort not set on R1.

### Step 3: AI Diagnosis
NetSage AI identifies each root cause, categorizes the OSI layers (L2, L3), cites exact evidence lines, and outputs remediation CLI scripts.

### Step 4: Human-in-the-Loop Review
The Human Lead reviews the diagnosis, verifies no conflicting commands exist, and marks the plan as **Accepted**.

### Step 5: Apply Remediation & Verify
Paste the remediation commands into SW1 and R1:
```cisco
SW1(config)# vlan 10
SW1(config-vlan)# name SALES
SW1(config-vlan)# exit

R1(config)# interface GigabitEthernet0/0.20
R1(config-subif)# encapsulation dot1Q 20
R1(config-subif)# ip address 192.168.20.1 255.255.255.0
R1(config-subif)# ip nat inside
R1(config)# interface GigabitEthernet0/0.10
R1(config-subif)# ip nat inside
R1(config)# ip route 0.0.0.0 0.0.0.0 203.0.113.1
```

### Step 6: Post-Fix Validation
- `PC-1> ping 192.168.10.1` -> **Success (100%)**
- `PC-2> ping 192.168.20.1` -> **Success (100%)**
- `PC-1> ping 192.168.20.50` -> **Success (100% Inter-VLAN Routing)**
- `PC-1> ping 203.0.113.1` -> **Success (100% NAT Overload to ISP)**
