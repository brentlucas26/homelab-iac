"""Explicit opt-in Restic repository on the user's chosen rclone remote."""
import argparse
import fcntl
import json
import subprocess
from pathlib import Path

from desktop import CONF, PROJECT, ROOT, run
from source import fresh

RCLONE = PROJECT / ".venv/bin/rclone"
REMOTE = "homelab-dr:"
DEST = REMOTE + "critical"
ARGS = ["-r", "rclone:" + DEST, "-o", "rclone.program=" + str(RCLONE),
        "--password-file", str(CONF / "offsite.password")]
REQUIRED = {"opnsense", "host", "switch", "ap"}
OPTIONAL = {"vault", "identity", "crafty", "amp"}


def files(directory, requested):
    if requested - OPTIONAL:
        raise ValueError("unknown application")
    result = []
    for name in sorted(REQUIRED | requested):
        hours = 8760 if name in {"ap", "switch"} else 24
        path = fresh(directory / (name + ".age"), hours)
        with path.open("rb") as stream:
            if stream.readline(32) != b"age-encryption.org/v1\n":
                raise ValueError("expected age ciphertext")
        result.append(path)
    return result


def budget(used, free, payload):
    if any(type(x) is not int or x < 0 for x in [used, free, payload]):
        raise ValueError("quota metrics unavailable")
    estimate = used + payload + 100_000_000
    if estimate >= 9_000_000_000 or free < payload + 500_000_000:
        raise ValueError("suspend upload: storage threshold")
    return "critical" if estimate >= 8e9 else "warning" if estimate >= 7e9 else "notice" if estimate >= 6e9 else "ok"


def main(action):
    with (ROOT / "desktop.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "init":
            run("init", options=ARGS)
            return
        fresh(ROOT / "desktop-success", 24)
        selected = set((CONF / "offsite-apps").read_text().split())
        paths = files(ROOT / "exports", selected)
        free = json.loads(subprocess.check_output([RCLONE, "about", REMOTE, "--json"]))["free"]
        used = json.loads(subprocess.check_output([RCLONE, "size", DEST, "--json"]))["bytes"]
        payload = sum(p.stat().st_size for p in paths)
        print(budget(used, free, payload), "stored bytes", used, "candidate bytes", payload)
        print("Selected:", ", ".join(p.name for p in paths))
        if action == "upload":
            run("backup", "--tag", "critical", *paths, options=ARGS)
            run("check", options=ARGS)
            (ROOT / "offsite-success").write_text("OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "plan", "upload"])
    main(parser.parse_args().action)
