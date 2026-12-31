"""Exercise both upgrade profiles using verified files from an supported empty export."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from check import KIT, PY, WORK, digest, run, save, snapshot

legacy = Path(sys.argv[1]).absolute()
release = json.loads((legacy / "plan/workspace.json").read_text())["workspace_version"]
assert release in {"0.6.0"}
expected = json.loads((KIT / f"assets/migrations/{release}.json").read_text())
target_version = (KIT / "assets/VERSION").read_text().strip()
assert json.loads((legacy / "plan/workspace.json").read_text()) == expected
script = KIT / "scripts/init_workspace.py"


def fixture(case, gate=False):
    root = WORK / case
    root.mkdir()
    (root / "README.md").write_text("project")
    (root / "plan").mkdir()
    (root / "plan/README.md").write_text("# Private index")
    (root / "plan/active").mkdir()
    (root / "plan/active/private.txt").write_text("preserve")
    obj = dict(expected)
    obj["files"] = {
        name: sha
        for name, sha in expected["files"].items()
        if gate or name != "plan/tools/inspect_project.py"
    }
    if not gate:
        obj["capabilities"] = ["plan", "session"]
    for name, sha in obj["files"].items():
        source = legacy / name
        assert source.resolve() == source and digest(source.read_bytes()) == sha
        dest = root / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, dest)
    (root / "plan/workspace.json").write_text(json.dumps(obj))
    return root


def upgrade(root, *extra, fail=False):
    return run(
        PY,
        "-I",
        "-B",
        script,
        "--target",
        root,
        "--upgrade",
        *extra,
        cwd=root,
        fail=fail,
    )


for gate in [False, True]:
    root = fixture(f"profile-{gate}", gate)
    before = snapshot(root)
    fixture_caps = json.loads((root / "plan/workspace.json").read_bytes())[
        "capabilities"
    ]
    preview = json.loads(upgrade(root, "--dry-run"))
    assert before == snapshot(root)
    assert json.loads(upgrade(root)) == preview
    after = snapshot(root)
    assert (
        json.loads((root / "plan/workspace.json").read_bytes())["capabilities"]
        == fixture_caps
    )
    assert not json.loads(upgrade(root, "--dry-run"))["update"]
    assert all(
        after[k] == v
        for k, v in before.items()
        if k in {"README.md", "plan/README.md", "plan/active/private.txt"}
    )
    assert (root / "plan/tools/inspect_project.py").exists() == gate
    assert (
        "plan/WORKSPACE_VERSION" not in after
        and "plan/.workspace-migration.json" not in after
    )
    upgrade(root)
    assert snapshot(root) == after
    run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=root)

for case in (
    "version",
    "source",
    "digest",
    "custom",
    "wrong",
    "symlink",
    "hardlink",
    "collision",
    "unknown",
):
    root = fixture(case)
    old = root / "plan/templates/task.md"
    if case in {"version", "source", "digest"}:
        meta = root / "plan/workspace.json"
        data = json.loads(meta.read_bytes())
        if case == "version":
            data["workspace_version"] = "0.9.0"
        if case == "source":
            data["source"]["skill"] = "other"
        if case == "digest":
            data["files"]["plan/templates/task.md"] = "0" * 64
        meta.write_text(json.dumps(data))
    if case == "custom":
        old.write_text("user")
    if case == "wrong":
        (root / "plan/WORKSPACE_VERSION").write_text("0.5.0")
    if case == "hardlink":
        os.link(old, root / "shared")
    if case == "symlink":
        (root / "plan/docs").symlink_to(root / "plan/tools")
    if case == "collision":
        (root / "plan/.workspace-migration.json").write_text("other migration")
    if case == "unknown":
        (root / "plan/workspace.json").write_text("{}")
    before = snapshot(root)
    upgrade(root, "--dry-run", fail=True)
    upgrade(root, fail=True)
    assert snapshot(root) == before

for invalid in ("0.5.0", "0.5.1", "0.6.99", "0.7.1", "0.8.0", "../0.6.0"):
    root = fixture("unsupported-" + invalid.replace("/", "-"))
    path = root / "plan/workspace.json"
    old = json.loads(path.read_bytes())
    old["workspace_version"] = invalid
    path.write_text(json.dumps(old))
    original = snapshot(root)
    for args in (["--dry-run"], []):
        message = upgrade(root, *args, fail=True)
        reason = "unrecognized workspace" if "/" in invalid else "unsupported workspace"
        assert reason in message and snapshot(root) == original

# A broken asset affects only a migration from that exact source.
copy = WORK / "kit"
shutil.copytree(KIT, copy)
folder = copy / "assets/migrations"
isolated = copy / "scripts/init_workspace.py"
root = fixture("valid-source")
run(PY, "-I", "-B", isolated, "--target", root, "--upgrade")
asset = folder / f"{release}.json"
root = fixture("damaged-source")
original = snapshot(root)
for mode in ("corrupt", "missing"):
    if mode == "corrupt":
        asset.write_text("{}")
    else:
        asset.unlink()
    for args in (["--dry-run"], []):
        error = run(
            PY, "-I", "-B", isolated, "--target", root, "--upgrade", *args, fail=True
        )
        assert str(asset) in error and snapshot(root) == original
clean = WORK / "no-history"
clean.mkdir()
(clean / "README.md").write_text("existing")
run(PY, "-I", "-B", isolated, "--target", clean)
first = snapshot(clean)
(clean / "plan/tools/session.py").unlink()
run(PY, "-I", "-B", isolated, "--target", clean, "--repair")
assert snapshot(clean) == first
offline = WORK / "offline"
run(PY, "-I", "-B", isolated, "--target", offline, "--export")
run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=offline)

target_meta = json.loads(
    (WORK / "profile-False" / "plan/workspace.json").read_text()
)
parallel_rel = next(
    (
        k
        for k, sha in target_meta["files"].items()
        if expected["files"].get(k) != sha
    ),
    "plan/tools/session.py",
)
parallel_name = Path(parallel_rel).name
for case in ("before", "after", "parallel", "permission", "parent"):
    root = fixture(case)
    initial = snapshot(root)
    injection = """
import sys,os
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import init_workspace as iw
import common
case,parallel_rel,parallel_name=sys.argv[2],sys.argv[3],sys.argv[4]
sys.argv=['test','--target',os.getcwd(),'--upgrade']
original=common.replace
def replace(fd,name,old,data):
    if case=="before" and name=="workspace.json":os._exit(71)
    if case=="permission" and name=="workspace.json":raise PermissionError('injected')
    original(fd,name,old,data)
    if case=="parallel" and name==parallel_name:Path(parallel_rel).write_text("parallel edit")
    if case=="after" and name=="workspace.json":os._exit(71)
common.replace=replace
apply=iw.apply
def swap(*args,**kw):
    Path('plan/templates').rename('moved')
    Path('plan/templates').symlink_to(Path.cwd()/'moved')
    apply(*args,**kw)
if case=="parent":iw.apply=swap
iw.main()
"""
    proc = subprocess.run(
        [PY, "-I", "-B", "-c", injection, script.parent, case, parallel_rel, parallel_name],
        cwd=root,
        capture_output=True,
    )
    assert proc.returncode != 0
    meta = root / "plan/workspace.json"
    if case in ("before", "after"):
        assert proc.returncode == 71
        assert (root / "plan/.workspace-migration.json").is_file()
        assert (
            json.loads(meta.read_text()).get("workspace_version") == target_version
        ) == (case == "after")
        for extra in (["--dry-run"], []):
            run(
                PY,
                "-I",
                "-B",
                "plan/tools/workspace.py",
                "upgrade",
                "--kit",
                KIT,
                *extra,
                cwd=root,
            )
        assert not (root / "plan/.workspace-migration.json").exists()
        assert not (root / "plan/WORKSPACE_VERSION").exists()
        run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=root)
    else:
        assert digest(meta.read_bytes()) == initial["plan/workspace.json"]
        if case == "permission":
            assert snapshot(root) == initial
        if case == "parallel":
            assert (root / parallel_rel).read_text() == "parallel edit"
        if case == "parent":
            assert (
                digest((root / "moved/task.md").read_bytes())
                == initial["plan/templates/task.md"]
            )
root = WORK / "partial"
(root / "plan/tools").mkdir(parents=True)
(root / "README.md").write_text("existing")
shutil.copyfile(
    KIT / "assets/workspace/plan/tools/check.py", root / "plan/tools/check.py"
)
run(PY, "-I", "-B", script, "--target", root)
run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=root)
save(
    previous=release,
    profiles=["plan+session", "dependency-check"],
    cases=[
        "version/source/digest",
        "preview",
        "repeat",
        "custom",
        "wrong marker",
        "symlink",
        "hardlink",
        "collision",
        "unknown schema",
        "exit before commit",
        "exit after commit",
        "concurrent edit",
        "permission",
        "parent swap",
        "resume partial init",
        "unsupported source and invalid identifiers",
        "missing or corrupt asset, independent source, init, repair, export",
    ],
)
