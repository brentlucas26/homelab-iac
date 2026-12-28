"""Exercise controller setup without a network or a live outage."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

import yaml

import install_collections as installer


def result(code):
    message = f"[ERROR]: default (https://galaxy.ansible.com) (HTTP Code: {code}, Message: error)"
    return CompletedProcess([], int(code != 200), stderr=message if code != 200 else "")


class Installer(unittest.TestCase):
    def check_calls(self, codes, fallback=False):
        with (patch.object(installer.subprocess, "run", side_effect=list(map(result, codes))) as run,
              patch.object(installer.time, "sleep") as sleep,
              patch.object(installer, "fallback") as backup,
              redirect_stdout(StringIO()), redirect_stderr(StringIO())):
            installer.main()
            self.assertEqual(run.call_count, len(codes))
            self.assertEqual(sleep.call_count, len(codes) - 1)
            self.assertEqual(backup.call_count, int(fallback))

    def test_success(self):
        self.check_calls([200])

    def test_transient(self):
        self.check_calls([503, 200])

    def test_outage(self):
        self.check_calls([503, 503], fallback=True)

    def test_not_found(self):
        with self.assertRaises(SystemExit) as error:
            self.check_calls([404])
        self.assertEqual(error.exception.code, 1)

    def test_release_pins(self):
        path = Path(__file__).resolve().parents[1] / "ansible/requirements.yml"
        entries = yaml.safe_load(path.read_text())["collections"]
        pins = {(e["name"], e["version"]) for e in entries if e.get("type") != "git"}
        self.assertEqual(pins, installer.RELEASES.keys())
        for sha in installer.RELEASES.values():
            self.assertRegex(sha, "^[0-9a-f]{40}$")


if __name__ == "__main__":
    unittest.main()
