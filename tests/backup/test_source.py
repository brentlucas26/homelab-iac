from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/backup"))
from source import completed


class Archives(unittest.TestCase):
    def test_completion_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name in ("dump", "lxc", "qemu-server"):
                (base / name).mkdir()
            (base / "lxc/140.conf").touch()
            path = base / "dump/vzdump-lxc-140-2026_12_23-02_00_00"
            path.with_suffix(".tar.zst").write_bytes(b"fixture")
            log = path.with_suffix(".log")
            log.write_text("ERROR: incomplete")
            with self.assertRaises(ValueError):
                list(completed(base, base))
            log.write_text("INFO: Finished Backup of VM 140 (00:00:07)")
            self.assertEqual(list(completed(base, base)), [path.with_suffix(".tar.zst")])
            (base / "qemu-server/200.conf").touch()
            with self.assertRaises(ValueError):
                list(completed(base, base))
