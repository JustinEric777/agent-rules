"""Offline checks in a synthetic workspace without importing any product code."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]


@pytest.fixture
def sample(tmp_path):
    root = tmp_path / "project"
    plan = root / "plan"
    manifest = json.loads((PLAN / "workspace.json").read_text())
    for name in manifest["files"]:
        f = root / name
        f.parent.mkdir(exist_ok=True, parents=True)
        f.write_bytes((PLAN.parent / name).read_bytes())
    (plan / "workspace.json").write_text(json.dumps(manifest))
    (plan / "README.md").write_text("# Test")
    return root


def invoke(root, *args, fail=False, cwd=None):
    def snapshot():
        return {
            p: hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*")
            if p.is_file()
        }

    before = snapshot()
    proc = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            root / "plan/tools/workspace.py",
            *args,
            "--kit",
            root / "missing",
        ],
        cwd=cwd or root,
        text=True,
        capture_output=True,
    )
    assert (proc.returncode != 0) == fail, (proc.stdout, proc.stderr)
    assert snapshot() == before
    return proc.stdout


def test_offline(sample):
    assert json.loads(invoke(sample, "status"))["available"] is None
    invoke(sample, "check", cwd=sample / "plan")
    invoke(sample, "upgrade", fail=True)
    invoke(sample, "repair", "--dry-run", fail=True)
    (sample / "plan/.git").touch()
    invoke(sample, "status", fail=True, cwd=sample / "plan")


def test_drift(sample):
    path = sample / "plan/templates/task.md"
    path.write_text("custom")
    assert json.loads(invoke(sample, "status"))["modified"] == [
        "plan/templates/task.md"
    ]
    invoke(sample, "check", fail=True)
    path.unlink()
    assert json.loads(invoke(sample, "status"))["missing"] == ["plan/templates/task.md"]
    path.symlink_to(sample / "plan/README.md")
    invoke(sample, "check", fail=True)


def test_bad_manifest(sample):
    path = sample / "plan/workspace.json"
    original = json.loads(path.read_text())
    for key in ("../escape", "plan/active/task.md", "/absolute"):
        path.write_text(json.dumps(dict(original, files={key: "0" * 64})))
        invoke(sample, "status", fail=True)
    path.write_text('{"files":{},"files":{}}')
    invoke(sample, "check", fail=True)
