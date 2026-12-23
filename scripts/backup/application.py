#!/usr/bin/python3 -I
"""Guest-side export. Install only in reviewed containers, never on PVE."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile


def snapshot(db, dest):
    src = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
    try:
        dst = sqlite3.connect(dest)
        try:
            src.backup(dst)
            if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("SQLite integrity check failed")
        finally:
            dst.close()
    finally:
        src.close()


def pack(app, cfg, output):
    paths = [Path(p) for p in cfg["paths"]]
    if not paths or any(not p.is_absolute() or p.resolve(strict=True) != p
                        or p == Path("/") for p in paths):
        raise ValueError("supply verified absolute data paths")
    with tempfile.TemporaryDirectory() as tmp:
        dump = Path(tmp) / "database"
        if app == "vault":
            root = Path("/var/lib/vaultwarden")
            if root not in paths:
                raise ValueError("include Vaultwarden data")
            snapshot(root / "db.sqlite3", dump)
        elif app == "identity":
            db = cfg["database"]
            if not db or not db.replace("_", "").isalnum():
                raise ValueError("confirm PostgreSQL database name")
            with dump.open("wb") as stream:
                subprocess.run(["runuser", "-u", "postgres", "--", "pg_dump", "-Fc", db],
                               stdout=stream, check=True, cwd="/")
            subprocess.run(["pg_restore", "--list", dump], stdout=subprocess.DEVNULL, check=True)
        elif app in ("crafty", "amp"):
            # Only use a completed immutable export from the game backup job.
            if len(paths) != 1 or not paths[0].is_file() or not paths[0].stat().st_size:
                raise ValueError("expected one completed save archive")
            import time
            if not 0 <= time.time() - paths[0].stat().st_mtime <= 6 * 3600:
                raise ValueError("game export expired")
        else:
            raise ValueError("unsupported app")

        def include(member):
            if not (member.isfile() or member.isdir()):
                raise ValueError("exclude special files and symlinks from the source set")
            if app == "vault" and Path(member.name).name.startswith("db.sqlite3"):
                return None
            return member

        with tarfile.open(fileobj=output, mode="w|gz") as tar:
            if dump.exists():
                tar.add(dump, arcname="database")
            for path in paths:
                tar.add(path, arcname="files/" + str(path.relative_to("/")), filter=include)


if __name__ == "__main__":
    config = json.loads(Path("/etc/homelab-export.json").read_text())
    if config["app"] != sys.argv[1]:
        sys.exit("guest identity mismatch")
    pack(config["app"], config, sys.stdout.buffer)
