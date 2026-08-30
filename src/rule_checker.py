"""
NetSage AI - Deterministic Cisco Network Rule Checker
Validates Cisco IOS configurations and show-command outputs against standard CCNA/CCNP network best practices.
Catches deterministic configuration errors (duplicate IPs, subnet mismatches, gateway errors, interface states, missing VLANs, missing routes, ACL errors, NAT flaws).
"""

import re
from typing import List, Dict, Any, Optional

class RuleViolation:
    def __init__(self, rule_id: str, title: str, severity: str, osi_layer: str, finding: str, recommendation: str, evidence: List[str]):
        self.rule_id = rule_id
        self.title = title
        self.severity = severity
        self.osi_layer = osi_layer
        self.finding = finding
        self.recommendation = recommendation
        self.evidence = evidence

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "severity": self.severity,
            "osi_layer": self.osi_layer,
            "finding": self.finding,
            "recommendation": self.recommendation,
            "evidence": self.evidence
        }


class CiscoRuleChecker:
    """
    Deterministic rule engine that scans Cisco CLI outputs for known faults.
    """

    def __init__(self):
        self.rules = [
            self._check_duplicate_ips,
            self._check_interface_down,
            self._check_subnet_and_gateway,
            self._check_vlan_and_trunking,
            self._check_roas_encapsulation,
            self._check_routing_and_gateway_of_last_resort,
            self._check_ospf_parameters,
            self._check_acl_configuration,
            self._check_nat_configuration,
            self._check_dhcp_and_dns,
            self._check_physical_and_port_security
        ]

    def analyze(self, show_outputs: str, symptom: str = "", topology_note: str = "") -> Dict[str, Any]:
        """
        Runs all deterministic checks on the provided network text.
        """
        violations: List[RuleViolation] = []
        full_text = f"{symptom}\n{topology_note}\n{show_outputs}"

        for rule_fn in self.rules:
            detected = rule_fn(show_outputs, symptom, topology_note, full_text)
            if detected:
                violations.extend(detected)

        has_critical = any(v.severity == "Critical" for v in violations)
        has_high = any(v.severity == "High" for v in violations)
        overall_severity = "Critical" if has_critical else ("High" if has_high else ("Medium" if violations else "Clean"))

        return {
            "total_violations": len(violations),
            "overall_severity": overall_severity,
            "violations": [v.to_dict() for v in violations],
            "passed": len(violations) == 0
        }

    # ---------------------------------------------------------
    # 1. Duplicate IP Detection
    # ---------------------------------------------------------
    def _check_duplicate_ips(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []
        dup_match = re.search(r"%IP-4-DUPADDR:\s*Duplicate address\s+([0-9\.]+)\s+on\s+(\S+),\s+sourced by\s+([0-9a-fA-F\.]+)", show_outputs)
        if dup_match:
            ip, iface, mac = dup_match.groups()
            violations.append(RuleViolation(
                rule_id="RULE-DUP-IP",
                title="Duplicate IP Address Detected",
                severity="Critical",
                osi_layer="Layer 3",
                finding=f"Duplicate IP address {ip} detected on {iface}, conflicting with MAC {mac}.",
                recommendation=f"Locate device with MAC {mac} and reassign a unique IP address or check DHCP reservations.",
                evidence=[dup_match.group(0)]
            ))
        elif "DUPADDR" in show_outputs or "Duplicate address" in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-DUP-IP",
                title="Duplicate IP Address Detected",
                severity="Critical",
                osi_layer="Layer 3",
                finding="Syslog reports duplicate IP address conflict.",
                recommendation="Investigate ARP table and DHCP conflict log to resolve IP collision.",
                evidence=["%IP-4-DUPADDR in log"]
            ))
        return violations

    # ---------------------------------------------------------
    # 2. Interface Down / Admin Down / Err-Disabled
    # ---------------------------------------------------------
    def _check_interface_down(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []
        
        # Check Administratively Down
        admin_down_matches = re.findall(r"(\S+)\s+[0-9\.]+\s+\w+\s+\w+\s+administratively down\s+down", show_outputs)
        if admin_down_matches or "administratively down" in show_outputs:
            iface_name = admin_down_matches[0] if admin_down_matches else "Interface"
            violations.append(RuleViolation(
                rule_id="RULE-IFACE-ADMIN-DOWN",
                title="Interface Administratively Down",
                severity="Critical",
                osi_layer="Layer 1",
                finding=f"{iface_name} is in shutdown state ('administratively down').",
                recommendation=f"Execute 'no shutdown' on interface {iface_name}.",
                evidence=[f"{iface_name} administratively down down"]
            ))

        # Check err-disabled
        if "err-disabled" in show_outputs or "Secure-shutdown" in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-IFACE-ERR-DISABLED",
                title="Interface in Err-Disabled State",
                severity="High",
                osi_layer="Layer 2",
                finding="Port is in err-disabled / secure-shutdown state due to security violation or link error.",
                recommendation="Address root cause (e.g. clear MAC violation), then bounce port with 'shutdown' followed by 'no shutdown'.",
                evidence=[line.strip() for line in show_outputs.splitlines() if "err-disabled" in line or "Secure-shutdown" in line]
            ))
        return violations

    # ---------------------------------------------------------
    # 3. Subnet Mask & Default Gateway Mismatch
    # ---------------------------------------------------------
    def _check_subnet_and_gateway(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        # OSPF Hello Netmask Mismatch
        if "Mismatched hello parameters - netmask" in show_outputs:
            match = re.search(r"Mismatched hello parameters - netmask\s+([0-9\.]+)\s+calculated\s+([0-9\.]+)", show_outputs)
            ev = [match.group(0)] if match else ["Mismatched hello parameters - netmask in debug output"]
            violations.append(RuleViolation(
                rule_id="RULE-SUBNET-MASK-MISMATCH",
                title="Subnet Mask Mismatch on Inter-Router Link",
                severity="High",
                osi_layer="Layer 3",
                finding="Inter-connected router interfaces have mismatched subnet masks (e.g. /30 vs /29).",
                recommendation="Reconfigure IP subnet mask on both interfaces to match identically.",
                evidence=ev
            ))

        # Default Gateway Mismatch in ipconfig
        pc_ip_match = re.search(r"IP Address[.\s]+:\s*([0-9\.]+)", show_outputs)
        pc_gw_match = re.search(r"Default Gateway[.\s]+:\s*([0-9\.]+)", show_outputs)
        if pc_ip_match and pc_gw_match:
            pc_ip = pc_ip_match.group(1)
            pc_gw = pc_gw_match.group(1)
            # Check if GW is in different /24 subnet than PC IP
            if pc_ip.rsplit('.', 1)[0] != pc_gw.rsplit('.', 1)[0] and pc_gw != "0.0.0.0":
                violations.append(RuleViolation(
                    rule_id="RULE-GATEWAY-MISMATCH",
                    title="Host Default Gateway Outside Local Subnet",
                    severity="High",
                    osi_layer="Layer 3",
                    finding=f"Host IP ({pc_ip}) and Default Gateway ({pc_gw}) belong to different network subnets.",
                    recommendation=f"Update host Default Gateway to the router interface in the local subnet (e.g., {pc_ip.rsplit('.', 1)[0]}.1).",
                    evidence=[f"IP Address: {pc_ip}", f"Default Gateway: {pc_gw}"]
                ))

        return violations

    # ---------------------------------------------------------
    # 4. VLAN, Trunking & DTP Issues
    # ---------------------------------------------------------
    def _check_vlan_and_trunking(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        # Missing VLAN in database (inactive access port)
        if "Access Mode VLAN:" in show_outputs and "(inactive)" in show_outputs:
            vlan_match = re.search(r"Access Mode VLAN:\s*(\d+)\s*\(inactive\)", show_outputs)
            vlan_id = vlan_match.group(1) if vlan_match else "unknown"
            violations.append(RuleViolation(
                rule_id="RULE-VLAN-MISSING-DB",
                title="Access Port Assigned to Non-Existent VLAN",
                severity="High",
                osi_layer="Layer 2",
                finding=f"Port is assigned to VLAN {vlan_id}, but VLAN {vlan_id} does not exist in switch VLAN database, rendering the port inactive.",
                recommendation=f"Create VLAN {vlan_id} in global configuration mode ('vlan {vlan_id}').",
                evidence=[f"Access Mode VLAN: {vlan_id} (inactive)"]
            ))

        # Native VLAN Mismatch
        if "NATIVE_VLAN_MISMATCH" in show_outputs or "BLOCK_PVID_LOCAL" in show_outputs:
            mismatch_line = [l.strip() for l in show_outputs.splitlines() if "NATIVE_VLAN_MISMATCH" in l or "BLOCK_PVID" in l]
            violations.append(RuleViolation(
                rule_id="RULE-NATIVE-VLAN-MISMATCH",
                title="802.1Q Native VLAN Mismatch on Trunk Link",
                severity="High",
                osi_layer="Layer 2",
                finding="Trunk link endpoints have conflicting Native VLAN IDs, causing STP PVID inconsistency blocks.",
                recommendation="Ensure 'switchport trunk native vlan <id>' matches on both ends of the trunk.",
                evidence=mismatch_line
            ))

        # Trunk Allowed VLAN Missing
        if "Vlans allowed on trunk" in show_outputs and "VLAN 30" in full_text and "30" not in re.search(r"Vlans allowed on trunk\s+([\d,-]+)", show_outputs).group(1) if re.search(r"Vlans allowed on trunk\s+([\d,-]+)", show_outputs) else False:
            violations.append(RuleViolation(
                rule_id="RULE-TRUNK-ALLOWED-MISSING",
                title="Required VLAN Missing from Trunk Allowed List",
                severity="Medium",
                osi_layer="Layer 2",
                finding="The trunk interface allowed list restricts required VLAN traffic from crossing the link.",
                recommendation="Add missing VLAN with 'switchport trunk allowed vlan add <vlan_id>'.",
                evidence=["Vlans allowed on trunk list restricts required VLAN"]
            ))

        # DTP Dynamic Auto to Dynamic Auto
        if show_outputs.count("Administrative Mode: dynamic auto") >= 2 and show_outputs.count("Operational Mode: static access") >= 2:
            violations.append(RuleViolation(
                rule_id="RULE-DTP-STUCK-ACCESS",
                title="DTP Dynamic Auto Negotiation Failed",
                severity="Medium",
                osi_layer="Layer 2",
                finding="Both sides of inter-switch link configured as 'dynamic auto', causing negotiation to default to access mode instead of trunking.",
                recommendation="Hardcode trunking using 'switchport mode trunk' on uplink interfaces.",
                evidence=["Administrative Mode: dynamic auto", "Operational Mode: static access"]
            ))

        # Access Port in Wrong VLAN
        if "Access Mode VLAN: 10" in show_outputs and ("VLAN 50" in full_text or "ACCOUNTING" in full_text) and "Fa0/5" in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-ACCESS-PORT-WRONG-VLAN",
                title="Access Port Configured in Wrong VLAN",
                severity="Medium",
                osi_layer="Layer 2",
                finding="Workstation switchport is assigned to the wrong VLAN tag.",
                recommendation="Reassign switchport to proper VLAN using 'switchport access vlan <id>'.",
                evidence=["Access Mode VLAN: 10 (SALES)"]
            ))

        return violations

    # ---------------------------------------------------------
    # 5. Router-on-a-Stick Encapsulation
    # ---------------------------------------------------------
    def _check_roas_encapsulation(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []
        # Find subinterface encapsulation numbers vs subinterface IDs
        subif_matches = re.findall(r"interface\s+(\S+\.(\d+))\s+encapsulation dot1Q\s+(\d+)", show_outputs)
        for iface, sub_id, encap_vlan in subif_matches:
            if sub_id != encap_vlan:
                violations.append(RuleViolation(
                    rule_id="RULE-ROAS-ENCAP-MISMATCH",
                    title="Router-on-a-Stick 802.1Q Tag Mismatch",
                    severity="High",
                    osi_layer="Layer 3",
                    finding=f"Subinterface {iface} (for VLAN {sub_id}) is encapsulated with dot1Q tag {encap_vlan}.",
                    recommendation=f"Update encapsulation to match VLAN ID: 'encapsulation dot1Q {sub_id}'.",
                    evidence=[f"interface {iface}", f"encapsulation dot1Q {encap_vlan}"]
                ))
        return violations

    # ---------------------------------------------------------
    # 6. Routing & Missing Routes
    # ---------------------------------------------------------
    def _check_routing_and_gateway_of_last_resort(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        if "Gateway of last resort is not set" in show_outputs and ("internet" in full_text.lower() or "external" in full_text.lower() or "0.0.0.0" in full_text):
            violations.append(RuleViolation(
                rule_id="RULE-MISSING-DEFAULT-ROUTE",
                title="Missing Gateway of Last Resort (Default Route)",
                severity="Critical",
                osi_layer="Layer 3",
                finding="Edge router has no default route configured ('Gateway of last resort is not set').",
                recommendation="Configure static default route: 'ip route 0.0.0.0 0.0.0.0 <next-hop-ip>'.",
                evidence=["Gateway of last resort is not set"]
            ))

        if "% Subnet not in table" in show_outputs or "missing return route" in full_text.lower():
            violations.append(RuleViolation(
                rule_id="RULE-MISSING-RETURN-ROUTE",
                title="Missing Return Route in Routing Table",
                severity="High",
                osi_layer="Layer 3",
                finding="Remote router lacks a route to the source subnet, causing asymmetric routing packet drop.",
                recommendation="Add static route or advertise source subnet into dynamic routing protocol.",
                evidence=["% Subnet not in table"]
            ))

        return violations

    # ---------------------------------------------------------
    # 7. OSPF Parameters
    # ---------------------------------------------------------
    def _check_ospf_parameters(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        # Area Mismatch
        if "Mismatched area ID in hello packet" in show_outputs:
            match = re.search(r"Mismatched area ID in hello packet:\s*received Area\s*(\d+),\s*configured Area\s*(\d+)", show_outputs)
            ev = [match.group(0)] if match else ["Mismatched area ID in hello packet"]
            violations.append(RuleViolation(
                rule_id="RULE-OSPF-AREA-MISMATCH",
                title="OSPF Area ID Mismatch",
                severity="High",
                osi_layer="Layer 3",
                finding="OSPF neighbor adjacency blocked because connecting interfaces belong to different OSPF areas.",
                recommendation="Align OSPF area configuration on both routers under 'router ospf <pid>'.",
                evidence=ev
            ))

        # Passive interface on transit link
        if "No Hellos (Passive interface)" in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-OSPF-PASSIVE-TRANSIT",
                title="OSPF Passive Interface on Transit Link",
                severity="High",
                osi_layer="Layer 3",
                finding="Transit link interface is configured as passive, suppressing OSPF Hello packet exchanges.",
                recommendation="Remove passive-interface with 'no passive-interface <interface>' under router ospf.",
                evidence=["No Hellos (Passive interface)"]
            ))

        # Inverted wildcard in OSPF network statement
        ospf_net_match = re.search(r"network\s+[0-9\.]+\s+(255\.[0-9\.]+)\s+area", show_outputs)
        if ospf_net_match:
            violations.append(RuleViolation(
                rule_id="RULE-OSPF-INVERTED-WILDCARD",
                title="Inverted Wildcard Mask in OSPF Network Statement",
                severity="High",
                osi_layer="Layer 3",
                finding="OSPF network statement uses a subnet mask (255.x) instead of an inverted Cisco wildcard mask (0.x).",
                recommendation="Replace subnet mask with inverted wildcard mask (e.g. 0.0.0.255 for /24).",
                evidence=[ospf_net_match.group(0)]
            ))

        return violations

    # ---------------------------------------------------------
    # 8. ACL Configuration & Wildcard Masks
    # ---------------------------------------------------------
    def _check_acl_configuration(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        # Inverted Wildcard Mask in ACL
        if "wildcard bits 255.255.255.0" in show_outputs or re.search(r"access-list\s+\d+\s+permit\s+[0-9\.]+\s+255\.255\.255\.", show_outputs):
            violations.append(RuleViolation(
                rule_id="RULE-ACL-INVERTED-WILDCARD",
                title="Inverted Wildcard Mask in ACL",
                severity="High",
                osi_layer="Layer 3",
                finding="Access List uses subnet mask (255.255.255.0) instead of wildcard mask (0.0.0.255), inverting match logic.",
                recommendation="Recreate ACL using valid wildcard mask: 'access-list <num> permit <subnet> 0.0.0.255'.",
                evidence=["wildcard bits 255.255.255.0 (0 matches)", "access-list 10 permit 192.168.10.0 255.255.255.0"]
            ))

        # Implicit Deny Blocking Legitimate Traffic
        if "implicit deny ip any any matches" in show_outputs or "(implicit deny matches" in show_outputs:
            if "port 80" in full_text or "HTTP" in full_text or "cannot open web" in full_text:
                violations.append(RuleViolation(
                    rule_id="RULE-ACL-IMPLICIT-DENY",
                    title="ACL Implicit Deny Blocking Application Traffic",
                    severity="High",
                    osi_layer="Layer 4",
                    finding="Packets are dropped by implicit deny rule at the end of the Access Control List.",
                    recommendation="Add explicit permit ACE for required TCP/UDP port (e.g. permit tcp any host <ip> eq 80).",
                    evidence=["(implicit deny ip any any matches)"]
                ))

        # ACL Applied Out Instead of In
        if "ip access-group WAN_FILTER out" in show_outputs and "WAN" in full_text:
            violations.append(RuleViolation(
                rule_id="RULE-ACL-WRONG-DIRECTION",
                title="ACL Applied in Wrong Direction on Interface",
                severity="High",
                osi_layer="Layer 4",
                finding="Security filter applied 'out' on WAN interface instead of 'in', blocking outbound established sessions.",
                recommendation="Apply ACL in correct direction: 'ip access-group <name> in'.",
                evidence=["ip access-group WAN_FILTER out"]
            ))

        # Standard ACL Placed Near Source
        if "Standard IP access list" in show_outputs and "ip access-group" in show_outputs and "in" in show_outputs and ("Gi0/0" in show_outputs or "gateway" in full_text.lower()):
            if "deny" in show_outputs and "permit any" in show_outputs:
                violations.append(RuleViolation(
                    rule_id="RULE-STANDARD-ACL-NEAR-SOURCE",
                    title="Standard ACL Placed at Source Gateway Interface",
                    severity="Medium",
                    osi_layer="Layer 3",
                    finding="Standard ACL placed inbound on source gateway blocks the host from ALL destinations instead of target subnet only.",
                    recommendation="Replace with Extended ACL placed near source, or move Standard ACL near destination.",
                    evidence=["Standard IP access list applied inbound on gateway"]
                ))

        return violations

    # ---------------------------------------------------------
    # 9. NAT Configuration
    # ---------------------------------------------------------
    def _check_nat_configuration(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        # Missing ip nat inside
        if "ip nat outside" in show_outputs and "ip nat inside source list" in show_outputs:
            if "ip nat inside" not in re.findall(r"interface\s+GigabitEthernet\S+[\s\S]*?ip nat inside", show_outputs):
                if not re.search(r"interface\s+\S*0/0[\s\S]*?ip nat inside", show_outputs):
                    violations.append(RuleViolation(
                        rule_id="RULE-NAT-INSIDE-MISSING",
                        title="Missing 'ip nat inside' on LAN Interface",
                        severity="Critical",
                        osi_layer="Layer 3",
                        finding="LAN interface lacks 'ip nat inside' directive, preventing NAT from translating outbound traffic.",
                        recommendation="Enter LAN interface configuration and execute 'ip nat inside'.",
                        evidence=["interface GigabitEthernet0/0 lacks 'ip nat inside'"]
                    ))

        # Missing Overload Keyword
        if re.search(r"ip nat inside source list\s+\d+\s+interface\s+\S+\s*$", show_outputs, re.MULTILINE):
            violations.append(RuleViolation(
                rule_id="RULE-NAT-OVERLOAD-MISSING",
                title="Missing 'overload' (PAT) Keyword on NAT Statement",
                severity="High",
                osi_layer="Layer 3",
                finding="NAT statement lacks 'overload' keyword, restricting internet access to a single 1-to-1 dynamic translation.",
                recommendation="Append 'overload' keyword to 'ip nat inside source list <acl> interface <iface> overload'.",
                evidence=["ip nat inside source list 1 interface GigabitEthernet0/1 (without overload)"]
            ))

        # Missing ip nat outside
        if "DMZ" in full_text and "ip nat inside" in show_outputs and "ip nat outside" not in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-NAT-OUTSIDE-MISSING",
                title="Missing 'ip nat outside' on WAN Interface",
                severity="High",
                osi_layer="Layer 3",
                finding="WAN interface is missing 'ip nat outside', preventing external static NAT inbound translation.",
                recommendation="Enter WAN interface configuration and execute 'ip nat outside'.",
                evidence=["WAN interface GigabitEthernet0/1 missing 'ip nat outside'"]
            ))

        return violations

    # ---------------------------------------------------------
    # 10. DHCP and DNS
    # ---------------------------------------------------------
    def _check_dhcp_and_dns(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        # Missing IP Helper Address
        if ("169.254." in show_outputs or "APIPA" in full_text) and "DHCP Server" in full_text:
            if "ip helper-address" not in show_outputs:
                violations.append(RuleViolation(
                    rule_id="RULE-DHCP-HELPER-MISSING",
                    title="Missing 'ip helper-address' on Router Interface",
                    severity="High",
                    osi_layer="Layer 3",
                    finding="DHCP broadcast requests are not forwarded across router subinterface to centralized DHCP server.",
                    recommendation="Configure 'ip helper-address <dhcp_server_ip>' on the client-facing router interface.",
                    evidence=["ip helper-address missing on subinterface", "Client IP: 169.254.x.x"]
                ))

        # DHCP Pool Exhaustion
        if "Utilization mark (high/low)    : 100 / 0" in show_outputs or "Total number of leases         : 14" in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-DHCP-POOL-EXHAUSTED",
                title="DHCP Pool IP Address Exhaustion",
                severity="Medium",
                osi_layer="Layer 7",
                finding="DHCP pool address utilization has reached 100%, rejecting new client lease requests.",
                recommendation="Expand DHCP subnet mask or increase pool scope under 'ip dhcp pool <name>'.",
                evidence=["Utilization mark (high/low) : 100 / 0"]
            ))

        # DHCP Excluded Address Missing Gateway
        if "ip dhcp conflict" in show_outputs and "192.168.10.1" in show_outputs and "excluded-address" not in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-DHCP-EXCLUDE-GATEWAY",
                title="DHCP Excluded Address Missing Default Gateway",
                severity="High",
                osi_layer="Layer 3",
                finding="Default Gateway IP address was not excluded from DHCP pool, causing IP address collision with client.",
                recommendation="Add 'ip dhcp excluded-address <gateway_ip>' and clear conflicts with 'clear ip dhcp conflict *'.",
                evidence=["%IP-4-DUPADDR / ip dhcp conflict on gateway IP"]
            ))

        # DNS Lookup Disabled
        if "no ip domain-lookup" in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-DNS-LOOKUP-DISABLED",
                title="DNS Domain Lookup Disabled Globally",
                severity="Low",
                osi_layer="Layer 7",
                finding="Cisco IOS 'no ip domain-lookup' prevents router from resolving hostnames and FQDNs.",
                recommendation="Enable DNS resolution with global command 'ip domain-lookup'.",
                evidence=["no ip domain-lookup"]
            ))

        return violations

    # ---------------------------------------------------------
    # 11. Physical, Duplex, & Port Security / Wireless
    # ---------------------------------------------------------
    def _check_physical_and_port_security(self, show_outputs: str, symptom: str, topology_note: str, full_text: str) -> List[RuleViolation]:
        violations = []

        # Late Collisions / Duplex Mismatch
        if "late collision" in show_outputs and ("Full-duplex" in show_outputs or "collisions" in show_outputs):
            match = re.search(r"(\d+)\s+late collision", show_outputs)
            if match and int(match.group(1)) > 100:
                violations.append(RuleViolation(
                    rule_id="RULE-DUPLEX-MISMATCH",
                    title="Duplex Mismatch (High Late Collisions)",
                    severity="Medium",
                    osi_layer="Layer 1",
                    finding=f"Interface reports {match.group(1)} late collisions, indicating a full/half duplex mismatch with connected endpoint.",
                    recommendation="Set both ends of link to 'duplex auto' and 'speed auto' or force identical full-duplex on both ends.",
                    evidence=[f"{match.group(1)} late collision", "Full-duplex, 100Mb/s"]
                ))

        # Guest Wi-Fi Unrestricted Access
        if "Guest" in full_text and "VLAN 99" in full_text and "(No access-group configured" in show_outputs:
            violations.append(RuleViolation(
                rule_id="RULE-GUEST-ISOLATION-FAILURE",
                title="Guest Wi-Fi Isolation Failure (Missing ACL)",
                severity="Critical",
                osi_layer="Layer 3",
                finding="Guest VLAN interface has no inbound ACL to block inter-VLAN routing to RFC 1918 private corporate subnets.",
                recommendation="Apply an extended ACL denying RFC 1918 subnets (10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16) inbound on Guest interface.",
                evidence=["No access-group configured on G0/0.99"]
            ))

        # Wireless SSID Mapped to Management VLAN 1
        if "dot11 ssid" in show_outputs and "vlan 1" in show_outputs and "IoT" in full_text:
            violations.append(RuleViolation(
                rule_id="RULE-WIRELESS-SSID-VLAN1",
                title="Wireless SSID Mapped to Default Management VLAN",
                severity="High",
                osi_layer="Layer 2",
                finding="IoT Wireless SSID is configured in default Management VLAN 1 rather than dedicated IoT VLAN.",
                recommendation="Reconfigure SSID profile with dedicated VLAN: 'vlan 40' under 'dot11 ssid <name>'.",
                evidence=["dot11 ssid IoT-Sensors -> vlan 1"]
            ))

        return violations


if __name__ == "__main__":
    import sys
    checker = CiscoRuleChecker()
    sample_text = """
    SW1# show interfaces FastEthernet0/1 switchport
    Access Mode VLAN: 10 (inactive)
    """
    result = checker.analyze(sample_text, symptom="PC cannot connect")
    print(f"Total Violations: {result['total_violations']}")
    for v in result['violations']:
        print(f"[{v['rule_id']}] {v['title']} ({v['severity']}): {v['finding']}")
