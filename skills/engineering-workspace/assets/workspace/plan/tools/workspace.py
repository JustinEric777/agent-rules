"""Local read-only health checks and explicit delegation to a trusted kit."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = "engineering-workspace"
LEGACY_SKILL = "python-project-scaffold"
META = "plan/workspace.json"
PENDING = "plan/.workspace-migration.json"
CAPS = ["plan", "session"]
OPTION = "dependency-check"
INSPECT = "plan/tools/inspect_project.py"
STANDARD = {
    "plan/templates/area.md",
    "plan/templates/task.md",
    "plan/templates/archive.md",
    "plan/tools/session.py",
    "plan/tools/check.py",
    "plan/tools/workspace.py",
    "plan/tests/test_workspace.py",
    "plan/tests/test_session.py",
    "plan/tests/test_plan.py",
    "plan/verification/README.md",
}


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("duplicate manifest keys")
    return obj


def parse(raw):
    data = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(data, dict):
        raise ValueError("invalid workspace.json")
    return data


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value)


def expected_source(version):
    parts = tuple(map(int, version.split(".")))
    return {"skill": LEGACY_SKILL if parts < (1, 0, 0) else SKILL}


def validate(data):
    caps = data.get("capabilities")
    files = data.get("files")
    ver = str(data.get("workspace_version"))
    if (
        data.get("schema_version") != 1
        or not re.fullmatch(r"\d+\.\d+\.\d+", ver)
        or data.get("source") != expected_source(ver)
        or caps not in [CAPS, CAPS + [OPTION]]
        or not isinstance(files, dict)
        or set(files) != STANDARD | ({INSPECT} if OPTION in caps else set())
        or not all(valid_digest(v) for v in files.values())
    ):
        raise ValueError("unrecognized workspace manifest or managed paths")


def regular(path):
    if path.resolve() != path or not path.is_file() or path.stat().st_size > 2**20:
        raise ValueError(f"unsafe or missing file {path}")
    return path.read_bytes()


def status(root):
    data = parse(regular(root / META))
    validate(data)
    missing = []
    modified = []
    for name, expected in data["files"].items():
        path = root / name
        if path.resolve() != path:
            raise ValueError(f"unsafe path {path}")
        if not path.exists():
            missing.append(name)
        elif hashlib.sha256(regular(path)).hexdigest() != expected:
            modified.append(name)
    marker = root / "plan/WORKSPACE_VERSION"
    return dict(
        installed=data["workspace_version"],
        capabilities=data["capabilities"],
        managed=len(data["files"]),
        missing=missing,
        modified=modified,
        pending=os.path.lexists(root / PENDING) or os.path.lexists(marker),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("status", "check", "upgrade", "repair", "export"))
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--target", type=Path)
    p.add_argument("--kit", type=Path, default=Path.home() / ".agents/skills" / SKILL)
    args = p.parse_args()
    if (args.action == "export") != (args.target is not None):
        p.error("--target is required only for export")
    if not Path.cwd().is_relative_to(ROOT) or any(
        os.path.lexists(d / ".git")
        for d in (Path.cwd(), *Path.cwd().parents)
        if d != ROOT and d.is_relative_to(ROOT)
    ):
        p.error("run in the owning project")
    kit = args.kit.absolute()
    try:
        version = regular(kit / "assets/VERSION").decode().strip()
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            raise ValueError("invalid source")
        regular(kit / "scripts/init_workspace.py")
        regular(kit / "scripts/common.py")
        if f"name: {SKILL}" not in regular(kit / "SKILL.md").decode().splitlines():
            raise ValueError("wrong skill")
    except (OSError, ValueError):
        version = None
    if args.action in ("status", "check"):
        state = status(ROOT)
        print(json.dumps(dict(**state, source=str(kit), available=version)), flush=True)
        if args.action == "check":
            rc = (
                subprocess.call(
                    [sys.executable, "-I", "-B", ROOT / "plan/tools/check.py"], cwd=ROOT
                )
                if "plan/tools/check.py" not in state["modified"] + state["missing"]
                and "plan/tools/session.py" not in state["modified"] + state["missing"]
                else 1
            )
            drift = state["modified"] or state["missing"] or state["pending"]
            return int(bool(rc or drift))
        return 0
    if not version:
        p.error("install a trusted engineering-workspace or specify --kit")
    target = args.target.resolve() if args.target else None
    if target and (target.is_relative_to(ROOT) or ROOT.is_relative_to(target)):
        p.error("export outside the project")
    if args.action != "export":
        data = parse(regular(ROOT / META))
        installed = data.get("workspace_version", data.get("version"))
        pattern = r"\d+\.\d+\.\d+"
        if not isinstance(installed, str) or not re.fullmatch(pattern, installed):
            p.error("unknown installed version")
        if tuple(map(int, version.split("."))) < tuple(map(int, installed.split("."))):
            p.error("downgrade refused")
    print(f"Using {kit} {version}", file=sys.stderr)
    cmd = [
        sys.executable,
        "-I",
        "-B",
        kit / "scripts/init_workspace.py",
        "--target",
        args.target or ROOT,
        "--" + args.action,
    ]
    if args.dry_run:
        cmd.append("--dry-run")
    return subprocess.call(cmd)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError) as exc:
        sys.exit(str(exc))
