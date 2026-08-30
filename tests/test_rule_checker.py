import unittest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from src.rule_checker import CiscoRuleChecker

class TestCiscoRuleChecker(unittest.TestCase):
    def setUp(self):
        self.checker = CiscoRuleChecker()

    def test_duplicate_ip_rule(self):
        sample = "%IP-4-DUPADDR: Duplicate address 192.168.10.1 on GigabitEthernet0/0, sourced by 0060.2f10.9902"
        res = self.checker.analyze(sample)
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-DUP-IP", rule_ids)
        self.assertEqual(res["overall_severity"], "Critical")

    def test_interface_admin_down_rule(self):
        sample = "GigabitEthernet0/1 10.254.1.2 YES manual administratively down down"
        res = self.checker.analyze(sample)
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-IFACE-ADMIN-DOWN", rule_ids)

    def test_missing_vlan_db_rule(self):
        sample = "Access Mode VLAN: 10 (inactive)"
        res = self.checker.analyze(sample)
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-VLAN-MISSING-DB", rule_ids)

    def test_roas_encapsulation_mismatch_rule(self):
        sample = """
        interface GigabitEthernet0/0.20
         encapsulation dot1Q 10
         ip address 192.168.20.1 255.255.255.0
        """
        res = self.checker.analyze(sample)
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-ROAS-ENCAP-MISMATCH", rule_ids)

    def test_missing_default_route_rule(self):
        sample = "Gateway of last resort is not set\nC 192.168.1.0/24 is directly connected"
        res = self.checker.analyze(sample, symptom="Cannot reach internet server")
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-MISSING-DEFAULT-ROUTE", rule_ids)

    def test_acl_inverted_wildcard_rule(self):
        sample = "Standard IP access list 10\n 10 permit 192.168.10.0, wildcard bits 255.255.255.0 (0 matches)"
        res = self.checker.analyze(sample)
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-ACL-INVERTED-WILDCARD", rule_ids)

    def test_nat_inside_missing_rule(self):
        sample = """
        interface GigabitEthernet0/1
         ip nat outside
        !
        ip nat inside source list 1 interface GigabitEthernet0/1 overload
        """
        res = self.checker.analyze(sample)
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-NAT-INSIDE-MISSING", rule_ids)

    def test_dhcp_pool_exhaustion_rule(self):
        sample = "Pool CONF_ROOM :\n Utilization mark (high/low)    : 100 / 0\n Total number of leases         : 14"
        res = self.checker.analyze(sample)
        rule_ids = [v["rule_id"] for v in res["violations"]]
        self.assertIn("RULE-DHCP-POOL-EXHAUSTED", rule_ids)
