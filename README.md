# NetSage AI: AI-Assisted Cisco Packet Tracer Troubleshooter

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://python.org)
[![Tests](https://img.shields.io/badge/tests-14%20passed-brightgreen.svg)](tests/)
[![Domain](https://img.shields.io/badge/domain-Networking%20Labs%20%2F%20CCNA-orange.svg)]()
[![Safety Rule](https://img.shields.io/badge/safety%20rule-Human%20Review%20Required-red.svg)]()

> **One-Sentence Summary**: An AI-assisted troubleshooter for Cisco Packet Tracer lab problems that reads symptoms and show-command outputs, identifies root causes across OSI Layers 1–7, suggests evidence-backed fixes, and enforces a mandatory human-in-the-loop review before executing remediation.

---

## Table of Contents
1. [Problem Statement & Background](#problem-statement--background)
2. [Project Architecture](#project-architecture)
3. [Key Deliverables & File Mapping](#key-deliverables--file-mapping)
4. [Dataset Specifications (32 Lab Cases)](#dataset-specifications-32-lab-cases)
5. [Deterministic Rule Checker](#deterministic-rule-checker)
6. [AI Prompt Library & Few-Shot Examples](#ai-prompt-library--few-shot-examples)
7. [Human Review System & Responsible AI Log](#human-review-system--responsible-ai-log)
8. [Interactive Web Dashboard & Demo Walkthrough](#interactive-web-dashboard--demo-walkthrough)
9. [Quick Start & Installation](#quick-start--installation)
10. [Automated Test Suite](#automated-test-suite)

---

## Problem Statement & Background
Junior network engineers often know individual Cisco IOS commands (`show ip interface brief`, `show ip route`, `show vlan brief`) but struggle to connect symptoms to the actual root cause. When a PC gets an IP address but cannot reach a server or the internet, is the problem VLAN tagging, routing, DHCP, DNS, ACL, or NAT?

**NetSage AI** acts as an AI diagnostic companion for Cisco lab networks. It ingests symptoms and verbatim CLI outputs, applies deterministic configuration checks, prompts an LLM with strict JSON schema constraints, and presents evidence-backed fixes to a senior network engineer for mandatory review.

---

## Project Architecture

```mermaid
flowchart TD
    A[Packet Tracer Lab Symptom & Show Outputs] --> B[Deterministic Rule Checker
Python CiscoRuleChecker]
    A --> C[AI Diagnosis Engine
Structured Prompt + JSON Schema]
    B --> D[Hybrid Diagnostic Synthesis]
    C --> D
    D --> E[Human Review Workbench
Accepted | Edited | Rejected]
    E -->|Approved / Corrected| F[Cisco CLI Remediation Script]
    F --> G[Packet Tracer Execution & Post-Fix Verification]
    E -->|Log Corrections| H[Responsible AI Log
Safety & Operational Risk Tracking]
```

---

## Key Deliverables & File Mapping

| Deliverable Item | Project Location | Description |
|---|---|---|
| **Case Dataset** | [`cases.csv`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/cases.csv) & [`data/cases.json`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/data/cases.json) | **32 comprehensive troubleshooting cases** across 8 CCNA domains with verbatim show outputs. |
| **Prompt Files** | [`diagnose_prompt.md`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/diagnose_prompt.md) & [`prompts/`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/prompts/) | Structured diagnostic prompts forcing strict JSON output with 3 worked few-shot examples. |
| **Python Rule Checker** | [`rule_checker.py`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/rule_checker.py) & [`src/rule_checker.py`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/src/rule_checker.py) | Deterministic Python engine checking duplicate IPs, subnet mismatches, missing VLANs, ACL errors, etc. |
| **Web Dashboard** | [`web/app.py`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/web/app.py) | Flask web app with Chart.js charts, Case Explorer, Review Workbench, and Diagnostic Sandbox. |
| **Responsible AI Log** | [`docs/responsible_ai_log.md`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/docs/responsible_ai_log.md) & [`data/responsible_ai_cases.json`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/data/responsible_ai_cases.json) | Detailed study of **6 cases** where AI made errors corrected by human engineers. |
| **Demo Script & Video Guide** | [`docs/demo_script.md`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/docs/demo_script.md) & [`run_demo.py`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/run_demo.py) | 5-10 minute presenter walkthrough script + automated terminal demo runner. |
| **Packet Tracer Lab** | [`packet_tracer_scenarios/`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/packet_tracer_scenarios/) | Broken configs, verified working configs, and reproduction guide for Packet Tracer 8.x. |

---

## Dataset Specifications (32 Lab Cases)

The dataset contains 32 cases across 8 core CCNA technology domains:
1. **VLAN & Trunking (6 cases)**: Missing VLAN in switch DB, native VLAN mismatch on 802.1Q trunk, allowed VLAN omitted, DTP negotiation failure, access port in wrong VLAN.
2. **Subnetting & Gateway (4 cases)**: Gateway outside host subnet, gateway IP mismatch, point-to-point subnet mask mismatch (/30 vs /29), duplicate gateway IP conflict.
3. **DHCP & DNS (5 cases)**: Missing `ip helper-address` on router, DHCP pool exhaustion, excluded-address overlap, unreachable DNS in DHCP option, global `no ip domain-lookup`.
4. **Routing (Static & OSPF) (5 cases)**: Missing default static route (`0.0.0.0 0.0.0.0`), OSPF area ID mismatch, passive-interface on transit link, inverted wildcard in OSPF network statement, missing return route.
5. **Access Control Lists (ACL) (4 cases)**: Implicit deny blocking web traffic, inverted wildcard mask (`255.255.255.0`), ACL applied outbound instead of inbound, standard ACL placed at source gateway.
6. **NAT / PAT (4 cases)**: Missing `ip nat inside` on LAN, missing `overload` keyword (PAT port exhaustion), NAT ACL omitting subnet, missing `ip nat outside` on DMZ.
7. **Wireless & Port Security (4 cases)**: Guest Wi-Fi isolation failure, switchport `err-disabled` from sticky MAC violation, duplex mismatch (late collisions), wireless SSID mapped to Management VLAN 1.

---

## Deterministic Rule Checker

The Python rule checker (`src/rule_checker.py`) performs deterministic parsing before LLM inference:
- `RULE-DUP-IP`: Scans for `%IP-4-DUPADDR` and duplicate ARP entries.
- `RULE-IFACE-ADMIN-DOWN`: Scans for `administratively down` state.
- `RULE-IFACE-ERR-DISABLED`: Detects `err-disabled` / `Secure-shutdown` states.
- `RULE-SUBNET-MASK-MISMATCH`: Detects OSPF hello parameter netmask mismatches.
- `RULE-GATEWAY-MISMATCH`: Compares host IP subnet vs configured Default Gateway IP.
- `RULE-VLAN-MISSING-DB`: Detects `Access Mode VLAN: X (inactive)`.
- `RULE-NATIVE-VLAN-MISMATCH`: Detects `%CDP-4-NATIVE_VLAN_MISMATCH` and STP PVID inconsistencies.
- `RULE-ROAS-ENCAP-MISMATCH`: Compares subinterface number with dot1Q encapsulation tag.
- `RULE-MISSING-DEFAULT-ROUTE`: Checks for `Gateway of last resort is not set`.
- `RULE-ACL-INVERTED-WILDCARD`: Detects `255.255.255.0` in ACL permit statements.
- `RULE-ACL-IMPLICIT-DENY`: Analyzes implicit deny drop counters on active filters.
- `RULE-NAT-INSIDE-MISSING`: Detects LAN interfaces lacking `ip nat inside`.
- `RULE-NAT-OVERLOAD-MISSING`: Flags dynamic NAT statements lacking `overload`.
- `RULE-DHCP-HELPER-MISSING`: Flags clients with APIPA (`169.254.x.x`) lacking relay config.
- `RULE-DUPLEX-MISMATCH`: Identifies high late collision counts on switchports.

---

## AI Prompt Library & Few-Shot Examples
The structured diagnostic prompt is located in `diagnose_prompt.md`. It forces the AI into a strict JSON schema:
```json
{
  "root_cause": "Technical summary of fault",
  "confidence": "High | Medium | Low",
  "confidence_score": 0.95,
  "confidence_rationale": "Why confidence level was selected",
  "osi_layer": "Layer 1 - Layer 7",
  "concept_tag": "VLAN | GATEWAY | DHCP | DNS | ROUTING | ACL | NAT | WIRELESS | SECURITY | PHYSICAL",
  "evidence": ["Verbatim quote from show command"],
  "next_command": "Single best verification command",
  "fix_steps": ["Cisco CLI remediation command 1", "command 2"],
  "risk_assessment": "Operational impact / risk level"
}
```
Includes **3 worked few-shot examples** demonstrating RoAS tag mismatches, ACL inverted wildcard masks, and missing NAT inside statements.

---

## Human Review System & Responsible AI Log

### Benchmark Agreement Rate
- **Total Cases**: 32
- **Human Accepted**: 26 (81.2% Agreement Rate)
- **Human Edited**: 3 (9.4%)
- **Human Rejected**: 3 (9.4%)

### 6 Responsible AI Case Studies
Documented in [`docs/responsible_ai_log.md`](file:///C:/Users/DELL/.gemini/antigravity/scratch/netsage-ai/docs/responsible_ai_log.md):
1. **CASE-019 (OSPF Inverted Wildcard)**: AI claimed physical link failure; Human corrected to inverted wildcard in OSPF network statement.
2. **CASE-021 (ACL Implicit Deny)**: AI suggested redundant static route; Human corrected to adding HTTP permit in ACL 101.
3. **CASE-002 (Native VLAN Mismatch)**: AI claimed IP conflict; Human identified CDP native VLAN mismatch causing STP blocking.
4. **CASE-026 (NAT Overload Missing)**: AI blamed hardware buffers; Human added `overload` keyword to enable PAT.
5. **CASE-004 (RoAS Encapsulation)**: AI blamed switch trunk pruning; Human corrected router subinterface encapsulation tag.
6. **CASE-030 (Port Security Err-Disabled)**: AI suggested `no shutdown`; Human cleared sticky MAC violation and bounced port.

---

## Quick Start & Installation

### Prerequisites
- Python 3.10+ (Python 3.14 compatible)
- Flask and requests (`pip install -r requirements.txt`)

### Run Automated Tests
```bash
python -m unittest discover tests
```

### Run Terminal Demo
```bash
python run_demo.py
```

### Launch Web Dashboard
```bash
python web/app.py
```
Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your web browser.

---

## License & Attribution
Developed for **Modern AI (Project 2: Applied AI + Network Troubleshooting)** under Cisco CCNA curriculum guidelines.
