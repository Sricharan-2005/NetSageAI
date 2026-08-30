# NetSage AI: Fast Triage & OSI Layer Classification

Analyze the following symptom and return a rapid triage assessment:

## Expected Output JSON
```json
{
  "suspected_layer": "Layer 1 | Layer 2 | Layer 3 | Layer 4 | Layer 7",
  "suspected_domain": "VLAN | GATEWAY | DHCP | DNS | ROUTING | ACL | NAT | WIRELESS | SECURITY | PHYSICAL",
  "priority": "Critical | High | Medium | Low",
  "initial_command_checklist": [
    "show ip interface brief",
    "show ip route",
    "show running-config"
  ]
}
```
