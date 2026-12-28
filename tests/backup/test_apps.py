import io
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/backup"))
import application


class Apps(unittest.TestCase):
    def test_wal(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "db"
            live = sqlite3.connect(db)
            live.execute("pragma journal_mode=wal")
            live.execute("create table demo as select 42 as id")
            live.commit()
            application.snapshot(db, db.parent / "copy")
            copy = sqlite3.connect(db.parent / "copy")
            self.assertEqual(copy.execute("select id from demo").fetchone(), (42,))
            live.close()
            copy.close()

    def test_no_live_world(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                application.pack("crafty", {"paths": [tmp]}, io.BytesIO())
