import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/backup"))
import desktop


class Desktop(unittest.TestCase):
    def test_coverage(self):
        rows = [(f"vzdump-lxc-{k}-2026_12_23-02_00_01.tar.zst", 3) for k in desktop.EXPECTED]
        self.assertEqual(len(desktop.inventory(rows)), 29)
        for bad in (rows[1:], rows + rows[:1], [("../file", 1)]):
            with self.assertRaises(ValueError):
                desktop.inventory(bad)

    def test_budget(self):
        desktop.room(0, 500e9, 150e9)
        for case in [(450e9, 500e9, 150e9), (0, 151e9, 150e9)]:
            with self.assertRaises(ValueError):
                desktop.room(*case)
