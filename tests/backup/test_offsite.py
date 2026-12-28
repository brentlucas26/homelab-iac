import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/backup"))
import offsite


class Cloud(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(offsite.budget(7_000_000_000, 2_000_000_000, 1), "warning")
        for bad in [(0, None, 1), (0, 20, 1), (8_800_000_000, 1_000_000_000, 100_000_000)]:
            with self.assertRaises(ValueError):
                offsite.budget(*bad)

    def test_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in offsite.REQUIRED | {"vault", "extra"}:
                (root / (name + ".age")).write_bytes(b"age-encryption.org/v1\ntest")
            self.assertEqual(len(offsite.files(root, set())), 4)
            with self.assertRaises(ValueError):
                offsite.files(root, {"../guest"})
            (root / "host.age").write_text("plain")
            with self.assertRaises(ValueError):
                offsite.files(root, set())
