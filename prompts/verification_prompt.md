# NetSage AI: Post-Fix Verification Prompt

Compare the **pre-fix show command output** with the **post-fix show command output** to verify complete fault resolution.

## Verification Checklist
1. Are interfaces in `up/up` state?
2. Is the routing table populated with the expected subnet or default gateway?
3. Are NAT translation entries appearing in `show ip nat translations`?
4. Are ACL hit counters incrementing for permitted packets without unexpected drops?
5. Has Spanning Tree settled into forwarding state without PVID inconsistency?

## Expected JSON Output
```json
{
  "is_resolved": true,
  "verification_status": "VERIFIED_PASS | PARTIAL_RECOVERY | STILL_BROKEN",
  "observed_improvements": [
    "Subinterface G0/0.20 now has 802.1Q encapsulation 20",
    "Pings from PC-2 to Gateway 192.168.20.1 succeed with 100% rate"
  ],
  "remaining_risks": "None identified"
}
```
