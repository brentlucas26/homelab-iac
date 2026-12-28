#!/usr/bin/python3 -I
"""PVE forced command. Install root-owned outside any guest mount."""
import os
from pathlib import Path
import shutil
import sys
import time

BASE = Path("/mnt/SSD1/backups")


def fresh(path, hours):
    if (path.is_symlink() or not path.is_file() or path.stat().st_size == 0
            or not 0 <= time.time() - path.stat().st_mtime <= hours * 3600):
        raise ValueError(f"unsafe, missing or stale export: {path.name}")
    return path


def serve(request, base=BASE):
    if request == "host":
        latest = max((base / "host").glob("pve-host-homelab-*.tar.gz"))
        with fresh(latest, 36).open("rb") as stream:
            shutil.copyfileobj(stream, sys.stdout.buffer)
        return
    raise ValueError("unsupported request")


if __name__ == "__main__":
    if not BASE.parent.is_mount() or BASE.resolve() != BASE:
        sys.exit("expected SSD1 mount missing")
    serve(os.environ.get("SSH_ORIGINAL_COMMAND", ""))
