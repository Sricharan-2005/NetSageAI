# NetSage AI: 5-to-10 Minute Presentation & Demonstration Script

## Overview & Metadata
- **Project Title**: NetSage AI - AI-Assisted Cisco Packet Tracer Troubleshooter with Human Review
- **Course**: Modern AI
- **Domain**: Networking Labs (Cisco Packet Tracer / CCNA)
- **Safety Rule**: Mandatory Human Review (Human-in-the-Loop)
- **Target Audience**: Network Engineering Instructors, Students, & System Administrators
- **Duration**: 7 to 8 minutes

---

## Timed Presentation Script & Narration

### Segment 1: Introduction & Problem Statement (0:00 - 1:30)
**Presenter (Camera / Title Slide):**
> "Hello everyone. Today we are presenting **NetSage AI**, an intelligent troubleshooting assistant built specifically for Cisco Packet Tracer and networking lab environments.
>
> Junior network engineers often memorize individual Cisco IOS commands, but struggle to connect symptoms to the actual root cause. When a workstation gets an IP address but cannot reach a server or the internet, is the problem a missing VLAN, a trunk native VLAN mismatch, a missing default route, an ACL implicit deny, a DHCP helper omission, or a NAT overload misconfiguration?
>
> NetSage AI solves this problem by parsing symptoms, network topologies, and verbatim Cisco `show` command outputs to identify root causes across OSI Layers 1 through 7, recommend precise verification commands, and provide evidence-backed CLI remediation. Crucially, NetSage AI enforces a **strict Human-in-the-Loop safety rule**: an AI recommendation is never blindly executed—it must be validated and signed off by a human engineer."

---

### Segment 2: System Architecture & Dataset (1:30 - 3:00)
**Screen Action**: *Open Web Dashboard on `http://127.0.0.1:5000` showing Overview Metrics and Charts.*

**Presenter:**
> "Let's take a look at our architecture and benchmark dataset.
> 
> 1. **Master Dataset of 32 Lab Cases**: We built 32 comprehensive, realistic troubleshooting scenarios covering 8 CCNA domains: VLANs, Subnetting & Gateways, DHCP, DNS, Routing (Static, OSPF, and Router-on-a-Stick), ACLs, NAT/PAT, and Wireless/Port Security.
> 2. **Deterministic Rule Engine**: Before and after AI diagnosis, our Python `CiscoRuleChecker` scans configurations for deterministic mistakes like duplicate IPs (`%IP-4-DUPADDR`), inverted wildcard masks (`255.255.255.0`), administratively down interfaces, and native VLAN mismatches.
> 3. **Structured Prompt Library**: The AI assistant operates under strict JSON schema constraints requiring root cause, confidence score, OSI layer, exact evidence citations, and CLI fix steps.
> 4. **Human Agreement Rate**: Across our 32 cases, the AI achieves an **81.2% initial agreement rate** (26 Accepted, 3 Edited, and 3 Rejected), allowing us to thoroughly benchmark the human review system."

---

### Segment 3: Live Broken Lab Demonstration (3:00 - 5:30)
**Screen Action**: *Navigate to `/demo` or run `python run_demo.py` in terminal showing the step-by-step Multi-VLAN Enterprise Gateway lab.*

**Presenter:**
> "Now let's demonstrate NetSage AI diagnosing an actual broken Packet Tracer lab:
>
> **The Problem:**
> In our enterprise lab, PC-1 (Sales VLAN 10) and PC-2 (Engineering VLAN 20) connect to Switch SW1 and Router R1. PC-1 cannot reach its gateway (port is inactive), and PC-2 cannot reach its gateway or the ISP server `203.0.113.1`.
>
> **Step 1: Automated Ingestion & Rule Check:**
> When we feed the `show ip int brief` and `show running-config` outputs into NetSage AI, the deterministic rule checker instantly flags:
> - `[RULE-VLAN-MISSING-DB]`: VLAN 10 was never created in SW1's database.
> - `[RULE-ROAS-ENCAP-MISMATCH]`: Subinterface `GigabitEthernet0/0.20` has `encapsulation dot1Q 10` instead of `dot1Q 20`.
> - `[RULE-NAT-INSIDE-MISSING]`: Router LAN interfaces lack `ip nat inside`.
> - `[RULE-MISSING-DEFAULT-ROUTE]`: Gateway of last resort is not set on R1.
>
> **Step 2: AI Diagnostic Reasoning:**
> NetSage AI synthesizes the evidence into structured JSON, pinpointing the exact OSI layers (Layer 2 for the VLAN database and Layer 3 for the subinterface tag and default route).
>
> **Step 3: Human Review Sign-Off:**
> The Human Reviewer verifies the proposed CLI commands to ensure no unintended interface bounces or ACL lockouts occur, and approves the fix.
>
> **Step 4 & 5: Fix Execution & Post-Fix Verification:**
> We apply the verified commands in Cisco IOS. Instantly, `ping 192.168.10.1`, `ping 192.168.20.50`, and `ping 203.0.113.1` succeed with 100% success rate."

---

### Segment 4: Responsible AI Log & Human Oversight (5:30 - 7:00)
**Screen Action**: *Navigate to `/responsible-ai` on the dashboard.*

**Presenter:**
> "One of the most important aspects of NetSage AI is our **Responsible AI Log**, where we document **6 real-world cases where the AI was wrong and required human intervention**:
>
> 1. **CASE-019 (OSPF Inverted Wildcard)**: The AI claimed a physical Layer 1 cable failure. The human engineer caught that the network statement used `255.255.255.0` instead of `0.0.0.255`. Unreviewed, this would have caused hours of wasted hardware dispatch.
> 2. **CASE-021 (ACL Implicit Deny)**: The AI hallucinated a missing route for HTTP drops. The human recognized that ACL 101's implicit deny was dropping TCP port 80.
> 3. **CASE-002 (Native VLAN Mismatch)**: The AI diagnosed an IP conflict. The human identified the `%CDP-4-NATIVE_VLAN_MISMATCH` syslog causing Spanning Tree PVID blocks.
> 4. **CASE-026 (NAT Overload Missing)**: The AI blamed hardware buffers when NAT port overload was missing.
> 5. **CASE-004 (RoAS Tag Mismatch)**: The AI blamed switch trunk pruning instead of router subinterface encapsulation.
> 6. **CASE-030 (Port Security Err-Disabled)**: The AI attempted `no shutdown` without clearing the sticky MAC violation.
>
> For each failure, we also added deterministic guardrail rules into `CiscoRuleChecker` so the system learns and prevents future recurrence."

---

### Segment 5: Conclusion & Summary (7:00 - 7:45)
**Presenter:**
> "In summary, NetSage AI combines:
> - Deterministic Python rule checks for 100% precision on common syntax errors.
> - Structured AI reasoning for multi-hop network synthesis.
> - A complete 32-case dataset across all CCNA domains.
> - An interactive web dashboard and CLI suite.
> - And most importantly, strict human-in-the-loop governance for responsible and safe AI deployment in networking.
>
> Thank you! We are ready for any questions."
