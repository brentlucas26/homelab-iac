"""Desktop-only pull. No implicit init, deletion, cloud upload or deployment."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from export import ROOT, SSH
from source import fresh

PROJECT = Path(__file__).resolve().parents[2]
RESTIC = PROJECT / ".venv/bin/restic"
REPO = Path("/mnt/d/Homelab-Backups/restic")
CONF = Path.home() / ".config/homelab-backup"
BUDGET = 500_000_000_000
DAILY = set("106 107 108 109 110 111 112 114 116 117 119 120 121 122 123 128 129 130 132 133 134 135 136 137 138 139 140 141".split())
EXPECTED = DAILY | {"100"}
OPTIONS = ["--repo", str(REPO), "--password-file", str(CONF / "desktop.password")]


def run(*args, options=OPTIONS, capture=False, **kwargs):
    return subprocess.run([RESTIC, *options, *args], check=True, text=True,
                          stdout=subprocess.PIPE if capture else None, **kwargs).stdout


def inventory(rows):
    found = {}
    for name, size in rows:
        match = re.fullmatch(r"vzdump-lxc-([0-9]+)-[0-9_]{10}-[0-9_]{8}\.tar\.zst", name)
        if not match or type(size) is not int or size <= 0:
            raise ValueError("bad archive metadata")
        vmid = match[1]
        if vmid in found:
            raise ValueError("duplicate guest")
        found[vmid] = (name, size)
    if found.keys() != EXPECTED:
        raise ValueError(f"review guest coverage: {sorted(found.keys() ^ EXPECTED)}")
    return found


def room(used, free, incoming):
    if used + incoming > BUDGET or free < incoming + 10_000_000_000:
        raise ValueError("insufficient backup budget or free space")


def pull():
    manifest = subprocess.check_output(SSH + ["list"], text=True)
    guests = inventory(json.loads(manifest))
    previous = json.loads(run("snapshots", "--json", capture=True))
    saved = {(tag, Path(path).name) for snap in previous
             for tag in snap.get("tags", []) for path in snap["paths"]}
    pending = [(key, name, size) for key, (name, size) in guests.items()
               if ("ct-" + key, name) not in saved]
    exports = ROOT / "exports"
    for device in ("switch", "ap"):
        fresh(exports / (device + ".age"), 365 * 24)
    subprocess.run([sys.executable, PROJECT / "scripts/backup/export.py", "host"], check=True)
    subprocess.run([PROJECT / ".venv/bin/ansible-playbook", "-i", "inventory/hosts.yml",
                    "playbooks/backup-network.yml"], cwd=PROJECT / "ansible", check=True)
    for name in ("host", "opnsense"):
        fresh(exports / (name + ".age"), 1)
    enabled = CONF / "apps"
    if enabled.exists():
        for app in enabled.read_text().split():
            if app not in {"vault", "identity", "crafty", "amp"}:
                raise ValueError("unknown app")
            with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
                path = Path(tmp) / "export"
                with path.open("wb") as stream:
                    subprocess.run(SSH + [app], stdout=stream, check=True)
                with path.open("rb") as stream:
                    if not stream.readline(32).startswith(b"age-encryption.org/v1"):
                        raise ValueError("bad age header")
                path.replace(exports / (app + ".age"))
    used = int(subprocess.check_output(["du", "-sb", REPO]).split()[0])
    room(used, shutil.disk_usage(REPO).free,
         sum(row[2] for row in pending) + sum(p.stat().st_size for p in exports.glob("*.age")) + 1_000_000_000)
    run("backup", "--tag", "infra", str(exports))
    for key, name, _ in pending:
        run("backup", "--tag", "ct-" + key, "--stdin-filename", name,
            "--stdin-from-command", "--", *SSH, "get", name)
    run("check")
    (ROOT / "desktop-success").write_text("OK")


def main(action):
    if not Path("/mnt/d").is_mount():
        raise SystemExit("D: not mounted")
    ROOT.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (ROOT / "desktop.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if action == "init":
            REPO.parent.mkdir(parents=True, exist_ok=True)
            run("init")
        elif action == "pull":
            pull()
        elif action == "status":
            fresh(ROOT / "desktop-success", 36)
            run("snapshots", "--latest", "1", "--group-by", "tags")
        else:
            run("check")
            run("forget", "--group-by", "tags", "--keep-last", "2",
                *(["--prune"] if action == "apply-retention" else ["--dry-run"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["init", "pull", "status", "plan-retention", "apply-retention"])
    main(parser.parse_args().action)
