import base64
import io
import os
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/backup"))
import export
import source


class Exports(unittest.TestCase):
    def test_xml(self):
        xml = b"<opnsense><interfaces/></opnsense>"
        self.assertEqual(export.validate("opnsense", base64.b64encode(xml)), xml)
        with self.assertRaises(ValueError):
            export.validate("opnsense", base64.b64encode(b"<wrong/>"))

    def test_host(self):
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:gz") as archive:
            for path in ["etc/fstab", "etc/pve/storage.cfg", "etc/network/interfaces"]:
                item = tarfile.TarInfo(path)
                item.size = 1
                archive.addfile(item, io.BytesIO(b"x"))
        self.assertTrue(export.validate("host", buf.getvalue()))

    def test_stale(self):
        with tempfile.NamedTemporaryFile() as f:
            f.write(b"x")
            f.flush()
            os.utime(f.name, (1, 1))
            with self.assertRaises(ValueError):
                source.fresh(Path(f.name), 36)

    def test_deny(self):
        with self.assertRaises(ValueError):
            source.serve("host; id")
