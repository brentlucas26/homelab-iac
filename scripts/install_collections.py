"""Run from ansible/ using the locked controller environment."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

import yaml

GALAXY = Path(sys.executable).with_name("ansible-galaxy")
INSTALL = [GALAXY, "collection", "install", "--force", "-p", "../.venv/collections"]
# Peeled Git commits from the matching ansible-collections release tags.
RELEASES = {
    ("community.proxmox", "2.1.0"): "db51fb20d0188635f8a411e28acbdf87d08d0def",
    ("community.sops", "2.5.2"): "1fafe5529a53e5900db9995b5b5ef60fd944d9b7",
    ("community.general", "14.0.1"): "bfe334c57c3962b6660bfdad1b589cc04223e58a",
    ("community.library_inventory_filtering_v1", "1.1.5"): "5f70dd8678885157cb186e8b64382a30cab3e12f",
    ("ansible.utils", "6.1.1"): "1f3e1bdfe2ba8904d397222dd6f90911d6f2402b",
}


def fallback():
    requirements = yaml.safe_load(Path("requirements.yml").read_text())["collections"]
    with tempfile.TemporaryDirectory() as tmp:
        sources = []
        for entry in requirements:
            name, version = entry["name"], entry["version"]
            if entry.get("type") == "git":
                url, commit = name, version
            else:
                commit = RELEASES.get((name, version))
                if not commit:
                    sys.exit(f"No verified fallback for {name} {version}")
                repo = name.removesuffix("_v1")
                url = f"https://github.com/ansible-collections/{repo}.git"
            path = Path(tmp) / str(len(sources))
            subprocess.run(["git", "init", "-q", path], check=True)
            subprocess.run(["git", "fetch", "-q", "--depth=1", url, commit], cwd=path, check=True)
            subprocess.run(["git", "checkout", "-q", "--detach", commit], cwd=path, check=True)
            if entry.get("type") != "git":
                meta = yaml.safe_load((path / "galaxy.yml").read_text())
                if (meta["namespace"] + "." + meta["name"], meta["version"]) != (name, version):
                    sys.exit(f"Fallback metadata mismatch for {name} {version}")
            sources.append(path)
        subprocess.run([*INSTALL, "--offline", *sources], check=True)


def main():
    for attempt in range(2):
        result = subprocess.run([*INSTALL, "-r", "requirements.yml"], text=True,
                                stderr=subprocess.PIPE)
        sys.stderr.write(result.stderr)
        if result.returncode == 0:
            return
        if not any("galaxy.ansible.com" in line and re.search(r"HTTP Code: (502|503|504)\b", line)
                   for line in result.stderr.splitlines()):
            sys.exit(result.returncode)
        if attempt == 0:
            print("Galaxy unavailable. Retrying in five seconds.", flush=True)
            time.sleep(5)
    print("Galaxy still unavailable. Installing pinned upstream commits.", flush=True)
    fallback()


if __name__ == "__main__":
    main()
