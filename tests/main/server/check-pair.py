"""Exercise a real pairing without printing the access link."""

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

log = Path(os.environ["XDG_RUNTIME_DIR"]) / "orca-remote-startup.log"
for _ in range(30):
    if log.exists():
        lines = log.read_text().splitlines()
        links = [line.removeprefix("Pairing URL: ") for line in lines if line.startswith("Pairing URL: ")]
        if links and links[-1].startswith("orca://pair?"):
            break
    time.sleep(1)
else:
    raise SystemExit("No startup pairing link")

assert stat.S_IMODE(log.stat().st_mode) == 0o600
link = links[-1]


def run(*args):
    result = subprocess.run(
        ["orca-ide", *args, "--pairing-code", link, "--json"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode:
        raise SystemExit(result.stderr.replace(link, "[redacted]") or "Orca command failed")
    result_json = json.loads(result.stdout)
    assert result_json["ok"], "Orca command returned an error"
    return result_json["result"]


status = run("status")
assert status["target"]["kind"] == "environment"
assert status["runtime"]["state"] == "ready"

worktree = Path.home() / "orca/workspaces/test-repo/sdk-test"
if sys.argv[1] == "create":
    run("repo", "add", "--path", "/project/test-repo")
    result = run("worktree", "create", "--repo", "path:/project/test-repo", "--name", "sdk-test", "--setup", "skip", "--no-parent")
    assert result["worktree"]["path"] == str(worktree)
    (worktree / "sdk-marker").write_text("persisted")
elif sys.argv[1] == "check":
    result = run("worktree", "show", "--worktree", "name:sdk-test")
    assert result["worktree"]["path"] == str(worktree)
    assert (worktree / "sdk-marker").read_text() == "persisted"
else:
    raise SystemExit("Expected create or check")
