"""Run selected production role tasks against fixtures without a firewall."""
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
TASKS = ROOT / "roles/opnsense/tasks"


def read(path):
    return yaml.safe_load(path.read_text())


class Verification(unittest.TestCase):
    def run_play(self, tasks, variables, failure=None):
        play = dict(hosts="localhost", connection="local", gather_facts=False, vars=variables, tasks=tasks)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fixture.yml"
            path.write_text(yaml.safe_dump([play]))
            result = subprocess.run(
                ["ansible-playbook", "-i", "localhost,", "--check", str(path)],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            )
        self.assertEqual(result.returncode, 2 if failure else 0, result.stdout)
        if failure:
            self.assertIn(failure, result.stdout)

    def test_vlan_rule_ownership(self):
        verify = read(TASKS / "verify.yml")
        rules = [t for t in verify if t["name"].startswith((
            "Collect active rule", "Reject untracked", "Assert managed rule counts"))]
        self.assertEqual(len(rules), 3)
        managed = dict(description="ANSIBLE DNS", interface="opt4", enabled="1")
        retired = dict(description="ANSIBLE retired", state="absent")
        for extra, failure in [
            (dict(interface="wan", enabled="1"), None),
            (dict(interface="", enabled="1", description="pass any"), "Unexpected enabled rule"),
            (dict(interface=" , ", enabled="1"), "Unexpected enabled rule"),
            (dict(enabled="1", is_automatic=True, description="Default deny"), None),
            (dict(enabled="1"), "Unexpected enabled rule"),
            (dict(interface=[], enabled="1"), "Unexpected enabled rule"),
            (dict(interface="", enabled="0"), None),
            (dict(interface="opt4", enabled="0"), None),
            (dict(interface="opt4", enabled="1", description="pass any"), "Unexpected enabled rule"),
            (dict(interface="opt4", enabled="1", description="ANSIBLE extra"), "Unexpected enabled rule"),
            (dict(interface="wan,opt4", enabled="1"), "Unexpected enabled rule"),
            (dict(interface="opt4", enabled="0", description="ANSIBLE retired"), "Unexpected rule count"),
        ]:
            with self.subTest(extra=extra):
                self.run_play(rules, dict(
                    opnsense_vlan_iface_map={50: "opt4"},
                    opnsense_firewall_rules=[managed, retired],
                    opnsense_firewall_rules_result=dict(json=dict(rows=[managed, extra])),
                ), failure)

    def test_alias_and_reservation_drift(self):
        verify = read(TASKS / "verify.yml")
        assertion = next(t for t in verify if t["name"].startswith("Assert firewall aliases"))
        for name in ("aliases", "reservations"):
            task, = read(TASKS / (name + ".yml"))
            compare = next(t for t in verify if t.get("ansible.builtin.import_tasks") == name + ".yml")
            self.assertTrue(compare["check_mode"])
            self.assertNotIn("notify", task)
            results = dict(opnsense_alias_result=dict(changed=False),
                           opnsense_reservation_result=dict(changed=False))
            results[task["register"]]["changed"] = True
            self.run_play([assertion], results, task["register"] + " is not changed")

    def test_xml_cleanup_on_failure(self):
        block = read(TASKS / "interfaces_ip.yml")[-1]
        allocate = block["block"][0]
        block["block"] = [allocate, {"ansible.builtin.fail": {"msg": "fixture"}}]
        block["rescue"] = [{"ansible.builtin.assert": {"that": "opnsense_config_tmp.path is defined"}}]
        block.pop("when")  # Exercise the local file lifecycle inside the check-mode harness.
        block["check_mode"] = False
        self.run_play([block, {
            "ansible.builtin.stat": {"path": "{{ opnsense_config_tmp.path }}"},
            "register": "after_cleanup", "check_mode": False,
        }, {"ansible.builtin.assert": {"that": "not after_cleanup.stat.exists"}}], {})

    def test_explicit_removals(self):
        tasks = []
        for filename, module, variable in [
            ("firewall", "rule", "opnsense_firewall_rules"),
            ("aliases", "alias", "opnsense_aliases"),
            ("reservations", "dnsmasq_host", "opnsense_dhcp_reservations"),
            ("legacy_leases", "dnsmasq_host", "opnsense_legacy_guests"),
        ]:
            key = "oxlorg.opnsense." + module
            task = next(t for t in read(TASKS / (filename + ".yml")) if key in t)
            tasks.append({
                "vars": {variable: [{"expected": "present"}, {"state": "absent", "expected": "absent"}],
                         "desired_state": task[key]["state"]},
                "loop": task["loop"],
                "ansible.builtin.assert": {"that": "desired_state == item.expected"},
            })
        self.run_play(tasks, {"opnsense_legacy_enabled": True})

    def test_admin_reservations(self):
        task = next(t for t in read(TASKS / "legacy.yml")
                    if t["name"].startswith("Require an active DHCP reservation"))
        inventory = read(ROOT / "inventory/group_vars/opnsense/vars.yml")
        self.run_play([task], inventory)
        admin = inventory["opnsense_home_admin_hosts"][0]
        lease = next(r for r in inventory["opnsense_dhcp_reservations"] if admin in r["ip"])
        for reservations in ([], [dict(lease, state="absent")], [dict(lease, ignore=True)],
                             [dict(lease, hardware_addr=[])], [lease, lease]):
            with self.subTest(reservations=reservations):
                self.run_play([task], dict(opnsense_home_admin_hosts=[admin],
                                           opnsense_dhcp_reservations=reservations),
                              "needs exactly one active DHCP reservation")

    def test_tunables(self):
        task = next(t for t in read(TASKS / "verify.yml")
                    if t.get("name") == "Assert system tunables have expected values")
        expected = read(ROOT / "inventory/group_vars/opnsense/vars.yml")["opnsense_tunables"]
        for override in ({}, {"value": "0"}, {"descr": "drift"}):
            with self.subTest(override=override):
                rows = [dict(expected[0], **override), *expected[1:]]
                self.run_play([task], dict(opnsense_tunables=expected,
                                          opnsense_live_tunables=dict(json=dict(rows=rows))),
                              "System tunable verification failed" if override else None)

    def test_read_only_requests(self):
        for path in TASKS.glob("*.yml"):
            tasks = read(path)
            while tasks:
                task = tasks.pop()
                tasks.extend(task.get("block", []))
                if "ansible.builtin.uri" in task:
                    method = task["ansible.builtin.uri"].get("method", "GET")
                    self.assertEqual(task.get("check_mode") is False, method == "GET", task["name"])

    def test_nat_targets(self):
        inventory = ROOT / "inventory/group_vars/opnsense"
        variables = dict(read(inventory / "vars.yml"), **read(inventory / "legacy.yml"))
        variables["opnsense_xbox_static_port"] = "present"
        xbox, = (r for r in variables["opnsense_dhcp_reservations"]
                 if r["description"] == "ANSIBLE IoT XBOX")
        xbox_ip, = xbox["ip"]
        variables["expected_xbox_ip"] = xbox_ip
        ports = [(r["protocol"], r["port"]) for r in variables["opnsense_port_forwards"]]
        self.assertIn(("UDP", 3074), ports)
        tasks = []
        for filename, module, checks in [
            ("forwards", "nat_destination", [
                "rule.target == {25566: '192.168.1.12', 32400: '192.168.1.111', 3074: expected_xbox_ip}[item.port]",
                "rule.destination_net == 'wanip'", "rule.interface == ['wan']",
                "rule.protocol == ('UDP' if item.port == 3074 else 'TCP')",
                "rule.associated_rule == 'rule'",
                "rule.local_port == rule.destination_port == item.port",
                "rule.state == (expected_xbox_state if item.port == 3074 else "
                "('present' if opnsense_legacy_enabled else 'absent'))",
            ]),
            ("xbox", "nat_source", [
                "rule.source_net == (expected_xbox_ip ~ '/32')", "rule.interface == 'wan'",
                "rule.static_port", "rule.protocol == 'UDP'", "rule.state == 'present'",
            ]),
        ]:
            task = read(TASKS / (filename + ".yml"))[0]
            task["vars"] = {"rule": task.pop("oxlorg.opnsense." + module)}
            task["ansible.builtin.assert"] = {"that": checks}
            tasks.append(task)
        forward, = (r for r in variables["opnsense_port_forwards"] if r["port"] == 3074)
        for enabled, state in [(True, "present"), (False, "present"), (True, "absent")]:
            forward["state"] = state
            self.run_play(tasks, dict(variables, opnsense_legacy_enabled=enabled,
                                      expected_xbox_state=state))

    def test_private_domains(self):
        inventory = read(ROOT / "inventory/group_vars/opnsense/vars.yml")
        required = inventory["opnsense_unbound_private_domains"]
        self.assertIn("plex.direct", [domain.lower() for domain in required])
        _, *collect = read(TASKS / "private_domains.yml")
        resolver = next(t for t in read(TASKS / "main.yml") if t["name"] == "Configure Unbound")
        update = next(t for t in resolver["block"]
                      if t["name"] == "Add missing Unbound private domains")
        verify = next(t for t in read(TASKS / "verify.yml")
                      if t["name"] == "Assert required Unbound private domains are present")
        body = update["ansible.builtin.uri"]["body"]["unbound"]["advanced"]
        for current, expected, missing in [
            ("", "plex.direct", True),
            ("local.test", "local.test,plex.direct", True),
            ({"plex.direct": {"selected": 1}}, "plex.direct", False),
            ("local.test,plex.direct", "local.test,plex.direct", False),
            ("local.test,PLEX.Direct", "local.test,PLEX.Direct", False),
        ]:
            with self.subTest(current=current):
                variables = dict(opnsense_unbound_private_domains=["Plex.direct"],
                                 opnsense_unbound_settings={"json": {"unbound": {
                                     "advanced": {"privatedomain": current}}}})
                checks = {"vars": {"payload": body}, "ansible.builtin.assert": {"that": [
                    f"({update['when']}) == {missing}",
                    f"payload.privatedomain == '{expected}'",
                ]}}
                self.run_play([*collect, checks, verify], variables,
                              "Missing Unbound private domains" if missing else None)

    def test_drift(self):
        block = next(t["block"] for t in read(TASKS / "verify.yml")
                     if t["name"].startswith("Check resolver"))
        tasks = []
        for task in block:
            if "ansible.builtin.import_tasks" not in task:
                tasks.append(task)
                continue
            self.assertTrue(task["check_mode"])
            self.assertNotIn("notify", task)
            for change in read(TASKS / task["ansible.builtin.import_tasks"]):
                self.assertNotIn("notify", change)
                key = change["register"]
                tasks.append({"ansible.builtin.debug": {"msg": key}, "register": key,
                              "changed_when": "drift == " + repr(key)})
        for drift in ("", "opnsense_resolver", "opnsense_blocklists",
                      "opnsense_domain_forwarders", "opnsense_dnat"):
            with self.subTest(drift=drift):
                self.run_play(tasks, dict(drift=drift, opnsense_manage_port_forwards=True),
                              drift + " is not changed" if drift else None)


if __name__ == "__main__":
    unittest.main()
