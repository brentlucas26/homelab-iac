"""Run only from the isolated drill. No SSH, drive D: or actual cloud."""
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/backup"))
import desktop
import offsite

home = Path.home()
if not (home / "drill-marker").is_file() or os.environ.get("RCLONE_CONFIG") != str(home / "rclone.conf"):
    raise SystemExit("use drill.sh")
repo = home / "desktop"
conf = desktop.CONF
out = desktop.ROOT / "exports"
for name in ("switch", "ap", "host"):
    (out / (name + ".age")).write_bytes((out / "opnsense.age").read_bytes())
(conf / "offsite-apps").write_text("")
(conf / "offsite.password").write_bytes((home / "password").read_bytes())
archive = "vzdump-lxc-140-2026_12_23-02_00_00.tar.zst"
options = ["-r", str(repo), "--password-file", str(home / "password")]
original = desktop.run


def isolated(*args, **kwargs):
    return original(*args, options=options, **kwargs)


def producer(args, **kwargs):
    # Only synthetic infrastructure exporters. Restic runs as a real subprocess.
    if args[0] in [sys.executable, desktop.PROJECT / ".venv/bin/ansible-playbook"]:
        return
    if args[0] != desktop.RESTIC:
        raise RuntimeError("unexpected command")
    return real_run(args, **kwargs)


real_run = desktop.subprocess.run
isolated("init", "-q")
mock = home / "fixture-source"
mock.write_text("#!/bin/sh\nset -eu\n[ \"$1\" = get ]\nprintf archive\n")
mock.chmod(0o700)
free = desktop.shutil.disk_usage(repo)._replace(free=100_000_000_000)
with (patch.object(desktop, "EXPECTED", {"140"}), patch.object(desktop, "REPO", repo),
      patch.object(desktop, "SSH", [str(mock)]), patch.object(desktop, "run", isolated),
      patch.object(desktop.shutil, "disk_usage", return_value=free),
      patch.object(desktop.subprocess, "run", producer),
      patch.object(desktop.subprocess, "check_output",
                   side_effect=[json.dumps([[archive, 7]]), b"0", json.dumps([[archive, 7]]), b"0"])):
    desktop.pull()
    desktop.pull()
snaps = json.loads(isolated("snapshots", "--json", capture=True))
assert sum(s["tags"] == ["ct-140"] for s in snaps) == 1
assert sum(s["tags"] == ["infra"] for s in snaps) == 2
print("PASS: repeated pulls skip unchanged guest archives")

remote = "fixture:" + str(home) + "/"
dest = remote + "critical"
with (patch.object(offsite, "REMOTE", remote), patch.object(offsite, "DEST", dest),
      patch.object(offsite, "ARGS", ["-r", "rclone:" + dest, *offsite.ARGS[2:]])):
    offsite.main("init")
    offsite.main("plan")
    offsite.main("upload")
    assert (desktop.ROOT / "offsite-success").exists()
print("PASS: quota preflight and local-only off-site workflow")
