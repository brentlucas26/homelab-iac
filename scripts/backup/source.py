#!/usr/bin/python3 -I
"""PVE forced command. Install root-owned outside any guest mount."""
import json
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


def completed(base, config=Path("/etc/pve")):
    guests = {p.stem for p in (config / "lxc").glob("*.conf")} - {"125", "126"}
    if list((config / "qemu-server").glob("*.conf")):
        raise ValueError("review VM coverage")
    for guest in sorted(guests):
        archive = max((base / "dump").glob(f"vzdump-lxc-{guest}-*.tar.zst"))
        log = archive.with_suffix("").with_suffix(".log")
        if f"Finished Backup of VM {guest} " not in log.read_text():
            raise ValueError("incomplete archive")
        yield fresh(archive, 8 * 24 if guest == "100" else 36)


def serve(request, base=BASE):
    if request not in {"list", "host", "vault", "identity", "crafty", "amp"} and not request.startswith("get "):
        raise ValueError("unsupported request")
    if base.stat().st_uid != 0 or base.stat().st_mode & 0o077:
        raise ValueError("restrict backup parent to root first")
    if request in {"vault", "identity", "crafty", "amp"}:
        with fresh(base / "apps" / (request + ".age"), 8).open("rb") as stream:
            shutil.copyfileobj(stream, sys.stdout.buffer)
        return
    if request == "list":
        print(json.dumps([(p.name, p.stat().st_size) for p in completed(base)]))
        return
    if request.startswith("get "):
        archive = next(p for p in completed(base) if request == "get " + p.name)
        with archive.open("rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            shutil.copyfileobj(stream, sys.stdout.buffer)
            if stream.tell() != size:
                raise ValueError("archive changed")
        return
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
