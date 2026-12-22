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
        play = dict(hosts="localhost", gather_facts=False, vars=variables, tasks=tasks)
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
