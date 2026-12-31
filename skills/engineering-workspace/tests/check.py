"""Standalone isolated workspace, export, repair and recovery fixtures."""

import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
PY_KIT = KIT.parent / "python-project-engineering"
tmp = tempfile.TemporaryDirectory(prefix="engineering-ws-")
WORK = Path(tmp.name)
PY = sys.executable


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(root):
    return {
        str(p.relative_to(root)): digest(p.read_bytes())
        for p in sorted(root.rglob("*"))
        if p.is_file() and not p.is_symlink()
    }


def run(*cmd, cwd=WORK, fail=False, **kw):
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, **kw)
    if (result.returncode != 0) != fail:
        raise AssertionError(
            (cmd, result.returncode, result.stdout[-1400:], result.stderr[-1400:])
        )
    return result.stdout + result.stderr


def tool(action, target, *args, **kw):
    return run(
        PY, "-B", KIT / "scripts" / f"{action}.py", "--target", target, *args, **kw
    )


def save(**kwargs):
    data = dict(
        version=(KIT / "assets/VERSION").read_text().strip(),
        python=sys.version.split()[0],
        **kwargs,
    )
    if path := os.getenv("ENGINEERING_RESULT"):
        Path(path).write_text(json.dumps(data))
    print(data)


def workspace():
    root = WORK / "clean"
    root.mkdir()
    (root / "README.md").write_text("existing")
    (root / "AGENTS.md").write_text("local")
    (root / "main.py").write_text("print(123)")
    (root / "verification").mkdir()
    (root / "verification/check.py").write_text("custom verifier")
    original = snapshot(root)
    tool("init_workspace", root, "--dry-run")
    assert original == snapshot(root)
    tool("init_workspace", root)
    restored = snapshot(root)
    assert all(restored[k] == v for k, v in original.items())
    assert all(k.startswith("plan/") for k in set(restored) - set(original))
    assert '"configured": false' in run(
        PY,
        "-I",
        "-B",
        "plan/tools/inspect_project.py",
        "--target",
        ".",
        "--check",
        cwd=root,
        fail=True,
    )
    assert "暂无" in run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=root)
    run(PY, "-I", "-B", "plan/tools/check.py", cwd=root)
    index = root / "plan/README.md"
    index.write_text("user task")
    before = snapshot(root)
    tool("init_workspace", root)
    assert before == snapshot(root)
    meta = root / "plan/workspace.json"
    rel = "plan/tools/session.py"
    script = root / rel
    local = root / "plan/tools/workspace.py"

    def maintain(*args, fail=False):
        return run(PY, "-I", "-B", local, *args, "--kit", KIT, cwd=root, fail=fail)

    custom = root / "plan/templates/task.md"
    custom.write_text("user")
    before = snapshot(root)
    assert "conflict" in maintain("upgrade", fail=True)
    assert before == snapshot(root)
    script.unlink()
    before = snapshot(root)
    maintain("repair", "--dry-run")
    assert before == snapshot(root)
    maintain("repair")
    assert digest(script.read_bytes()) == restored[rel] and custom.read_text() == "user"
    custom.write_bytes((KIT / "assets/workspace/plan/templates/task.md").read_bytes())
    before = snapshot(root)
    maintain("upgrade")
    assert before == snapshot(root) and index.read_text() == "user task"
    raw = meta.read_bytes()
    obj = json.loads(raw)
    obj["workspace_version"] = "9.0.0"
    meta.write_text(json.dumps(obj))
    maintain("upgrade", fail=True)
    meta.write_bytes(raw)
    export = WORK / "export"
    maintain("export", "--target", export, "--dry-run")
    assert not export.exists()
    maintain("export", "--target", export)
    assert [d.name for d in export.iterdir()] == ["plan"]
    maintain("export", "--target", export, fail=True)
    offline = WORK / "other machine"
    shutil.copytree(export, offline)
    detached = dict(os.environ, HOME=str(WORK / "offline-user"))
    status = run(
        PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=offline, env=detached
    )
    assert json.loads(status.splitlines()[0])["available"] is None
    (offline / "hello.py").write_text("pass")
    (offline / "pyproject.toml").write_text(
        '[tool.engineering.modules]\nhello="cli"\n[tool.engineering.allowed]\nhello=[]'
    )
    run(
        PY,
        "-I",
        "-B",
        "plan/tools/inspect_project.py",
        "--target",
        ".",
        "--check",
        cwd=offline,
        env=detached,
    )
    assert "暂无" in run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=offline)
    if shutil.which("ruff"):
        run(
            "ruff",
            "check",
            "--no-cache",
            "--target-version",
            "py312",
            "--line-length",
            "88",
            "--select",
            "E,F,I,UP,B,SIM",
            "plan/tools",
            "plan/tests",
            cwd=offline,
        )
    candidate = WORK / "candidate"
    candidate.mkdir()
    (candidate / "README.md").write_text("existing")
    backup = WORK / "private"
    manifest = dict(project="example", source="fixture", files={})
    for rel in [
        "plan/README.md",
        "tests/test_demo.py",
        "verification/reports/current/x/result.json",
    ]:
        f = backup / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(
            "current task"
            if rel.startswith("plan")
            else "{}"
            if rel.endswith("json")
            else "def test_demo(): assert True"
        )
        manifest["files"][rel] = digest(f.read_bytes())
    meta = backup / "manifest.json"
    meta.write_text(json.dumps(manifest))
    args = [
        "--backup",
        backup,
        "--source",
        "fixture",
        "--project",
        "example",
        "--sha256",
        digest(meta.read_bytes()),
    ]
    tool("init_workspace", candidate, *args, "--project", "other", fail=True)
    f.write_text("wrong")
    tool("init_workspace", candidate, *args, fail=True)
    assert not (candidate / "plan").exists()
    f.write_text("{}")
    tool("init_workspace", candidate, *args)
    assert all(snapshot(candidate)[k] == v for k, v in manifest["files"].items())
    assert "current task" in run(PY, "plan/tools/session.py", "show", cwd=candidate)
    p = candidate / "plan/tools/check.py"
    p.rename(candidate / "original")
    p.symlink_to(root / "AGENTS.md")
    tool("init_workspace", candidate, fail=True)
    sys.path.insert(0, str(KIT / "scripts"))
    import common

    example = WORK / "interrupted"
    real = os.open
    for exc in (PermissionError, KeyboardInterrupt):

        def broken(path, *args, **kw):
            if path == "second":
                raise exc()
            return real(path, *args, **kw)

        with patch.object(os, "open", side_effect=broken), contextlib.suppress(exc):
            common.apply(example, {"dir/a": b"a", "second": b"b"}, False)
        assert not example.exists()
    common.apply(example, {"dir/a": b"a", "second": b"b"}, False)
    assert len(snapshot(example)) == 2
    # Non-Python Go repo auto-selects general (plan + session) without inspect_project.py.
    go_repo = WORK / "go-repo"
    go_repo.mkdir()
    (go_repo / "go.mod").write_text("module example.com/demo\n\ngo 1.24.0\n")
    tool("init_workspace", go_repo)
    go_meta = json.loads((go_repo / "plan/workspace.json").read_text())
    assert go_meta["capabilities"] == ["plan", "session"]
    assert go_meta["source"] == {"skill": "engineering-workspace"}
    assert not (go_repo / "plan/tools/inspect_project.py").exists()
    run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=go_repo)
    run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=go_repo)
    # Non-Python Rust workspace auto-selects general (plan + session) without inspect_project.py.
    rs_repo = WORK / "rust-repo"
    rs_repo.mkdir()
    (rs_repo / "Cargo.toml").write_text('[workspace]\nmembers = []\n')
    tool("init_workspace", rs_repo)
    rs_meta = json.loads((rs_repo / "plan/workspace.json").read_text())
    assert rs_meta["capabilities"] == ["plan", "session"]
    assert rs_meta["source"] == {"skill": "engineering-workspace"}
    assert not (rs_repo / "plan/tools/inspect_project.py").exists()
    run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=rs_repo)
    run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=rs_repo)
    save(
        committed_files=len(original),
        candidate="synthetic existing repository",
        cases=[
            "preview",
            "upgrade and custom conflicts",
            "repair preserves edits",
            "downgrade refused",
            "offline export + detached gate",
            "local session",
            "preserve custom",
            "no false pass",
            "backup identity and digest",
            "restore",
            "link",
            "injected PermissionError",
            "injected interrupt",
            "retry",
            "go/rust general profile auto-select",
        ],
    )


if __name__ == "__main__":
    {"workspace": workspace}[sys.argv[1]]()
