"""Seal small exports locally. Only ciphertext is written to the destination."""
import argparse
import base64
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path.home() / ".local/share/homelab-backup"
SSH = ["ssh", "-T", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
       "-oConnectTimeout=10", "-oServerAliveInterval=30", "pve-backup"]
LIMIT = 32 * 1024**2


def validate(name, data):
    if not data or len(data) > LIMIT:
        raise ValueError("missing or oversized input")
    if name == "opnsense":
        data = base64.b64decode(data, validate=True)
        root = ET.fromstring(data)
        if root.tag != "opnsense" or root.find("interfaces") is None:
            raise ValueError("unexpected firewall configuration")
    if name == "host":
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            paths = {m.name.lstrip("/") for m in archive if m.isfile() and m.size}
        for path in ("etc/network/interfaces", "etc/fstab", "etc/pve/storage.cfg"):
            if path not in paths:
                raise ValueError(f"host export missing {path}")
    return data


def seal(name, data, root=ROOT):
    recipient = (Path.home() / ".config/homelab-backup/recipient").read_text().strip()
    if not recipient.startswith("age1"):
        raise ValueError("expected a public age recipient")
    out = root / "exports"
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
        path = Path(tmp.name)
        try:
            subprocess.run(["age", "-r", recipient], input=validate(name, data),
                           stdout=tmp, check=True)
            tmp.flush()
            os.fsync(tmp.fileno())
            path.replace(out / (name + ".age"))
        finally:
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=["opnsense", "host", "switch", "ap"])
    name = parser.parse_args().source
    if name == "host":
        with subprocess.Popen(SSH + ["host"], stdout=subprocess.PIPE) as proc:
            data = proc.stdout.read(LIMIT + 1)
            if len(data) > LIMIT:
                proc.kill()
            if proc.wait():
                sys.exit("host export failed")
    else:
        data = sys.stdin.buffer.read(LIMIT + 1)
    seal(name, data)
