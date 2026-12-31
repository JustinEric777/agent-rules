"""Install, upgrade, repair, export or restore a local Plan workspace."""

import fcntl
import hashlib
import json
import os
import re
import sys
from contextlib import contextmanager
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import BASE, apply, child, directory, parser, safe  # noqa: E402

TEMPLATE = BASE / "assets/workspace"
sys.path.insert(0, str(safe(TEMPLATE / "plan/tools")))
import workspace as ws  # noqa: E402

MARKER = "plan/WORKSPACE_VERSION"
MUTABLE = ("plan/README.md", "plan/docs/engineering.md")
PYTHON_SKILL = "python-project-engineering"
# Reviewed releases only. The installer verifies the same literal without importing it.
MIGRATIONS = {
    "0.7.0": "e6964bfbf0c2cdba37747336499a9fd3401a76de457ceefb0f5afbfc97916237",
}


def supported(release, current, previous, pins):
    """Previous means the previous published series, even across a major release."""
    if release not in pins or not re.fullmatch(
        r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", release
    ):
        return False
    source = tuple(map(int, release.split(".")))
    target = tuple(map(int, current.split(".")))
    return source < target and source[:2] in (previous, target[:2])


def trusted_release(release, current):
    if not supported(release, current, (0, 7), MIGRATIONS):
        raise ValueError(f"unsupported workspace {release}, use a matching earlier kit")
    checksum = MIGRATIONS[release]
    path = BASE / "assets/migrations" / f"{release}.json"
    raw = ws.regular(path)
    if path.stat().st_nlink != 1 or digest(raw) != checksum:
        raise ValueError(f"untrusted migration asset: {path}")
    data = ws.parse(raw)
    ws.validate(data)
    if data["workspace_version"] != release or ws.OPTION not in data["capabilities"]:
        raise ValueError(f"inconsistent migration asset: {path}")
    return data


def python_inspector(version, kit_override=None):
    kit = safe(kit_override) if kit_override else safe(BASE.parent / PYTHON_SKILL)
    peer = ws.regular(kit / "assets/VERSION").decode().strip()
    if peer != version:
        raise ValueError(
            f"matching {PYTHON_SKILL} {version} required for dependency-check"
        )
    return ws.regular(kit / "scripts/inspect_project.py")


def restore(args):
    manifest = safe(args.backup) / "manifest.json"
    if (
        not args.project
        or not args.source
        or not args.sha256
        or not safe(manifest).is_file()
    ):
        raise ValueError("supply project, source and trusted manifest digest")
    data = manifest.read_bytes()
    if hashlib.sha256(data).hexdigest() != args.sha256:
        raise ValueError("manifest changed")
    obj = ws.parse(data)
    if (obj["project"], obj["source"]) != (args.project, args.source):
        raise ValueError("wrong backup")
    files = {}
    for rel, digest_val in obj["files"].items():
        f = child(manifest.parent, rel)
        if (
            str(Path(rel)) != rel
            or not rel.startswith(("plan/", "tests/", "verification/"))
            or rel in {ws.META, MARKER, ws.PENDING}
            or rel.startswith(("plan/tools/", "plan/templates/", "plan/tests/"))
            or not f.is_file()
        ):
            raise ValueError(rel)
        data = f.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest_val:
            raise ValueError(rel)
        files[rel] = data
    return files


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def read(root, name):
    path = child(root, name)
    return ws.regular(path) if path.exists() else None


@contextmanager
def locked(root, dry):
    if dry:
        yield
        return
    base = next(p for p in (root, *root.parents) if p.is_dir())
    fd = os.open(base, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if not os.path.samestat(os.fstat(fd), safe(base).stat()):
            raise ValueError("target replaced")
        yield
    finally:
        os.close(fd)


def retire(root, name, expected):
    path = child(root, name)
    if not path.exists():
        return
    with directory(path.parent, []) as fd:
        stat = path.stat()
        if (
            stat.st_nlink != 1
            or digest(ws.regular(path)) != expected
            or not os.path.samestat(
                stat, os.stat(path.name, dir_fd=fd, follow_symlinks=False)
            )
        ):
            raise ValueError("changed during retirement: " + name)
        os.unlink(path.name, dir_fd=fd)


def default_capabilities(root, args):
    profile = getattr(args, "profile", "auto")
    if profile == "general":
        return list(ws.CAPS)
    if profile == "python" or args.export:
        return ws.CAPS + [ws.OPTION]
    if (
        ((root / "go.mod").is_file() or (root / "Cargo.toml").is_file())
        and not (root / "pyproject.toml").is_file()
        and not any(root.glob("*.py"))
    ):
        return list(ws.CAPS)
    return ws.CAPS + [ws.OPTION]


def execute(root, args):
    version = ws.regular(BASE / "assets/VERSION").decode().strip()
    if version != "1.0.0":
        raise ValueError("unsupported template version")
    prior = read(root, ws.META)
    marker = read(root, MARKER)
    journal = read(root, ws.PENDING)
    old = ws.parse(prior) if prior is not None else None
    migrating = False
    caps = default_capabilities(root, args)
    if marker is not None:
        raise ValueError("finish older migrations with their matching kits first")
    if old is not None:
        ws.validate(old)
        caps = old["capabilities"]
        if old["workspace_version"] != version:
            if not args.upgrade:
                raise ValueError(
                    "use --upgrade with a trusted source or a matching kit"
                )
            expected = trusted_release(old["workspace_version"], version)
            expected["capabilities"] = caps
            if ws.OPTION not in caps:
                expected["files"].pop(ws.INSPECT)
            if old != expected:
                raise ValueError("manifest differs from trusted migration source")
            migrating = True
    elif args.repair or args.upgrade or marker is not None or journal is not None:
        raise ValueError("missing manifest, restore a trusted backup")
    if journal is not None and not args.upgrade:
        raise ValueError("interrupted migration, review --upgrade --dry-run")
    templates = {name: ws.regular(TEMPLATE / name) for name in sorted(ws.STANDARD)}
    if ws.OPTION in caps:
        templates[ws.INSPECT] = python_inspector(version, args.python_kit)
    hashes = {k: digest(v) for k, v in templates.items()}
    meta = dict(
        schema_version=1,
        workspace_version=version,
        source=dict(skill=ws.SKILL),
        capabilities=caps,
        files=hashes,
    )
    if old is not None and not migrating and old != meta:
        raise ValueError("manifest differs from trusted release")
    pending = encoded(
        dict(migration=f"upgrade-to-{version}", target=digest(encoded(meta)))
    )
    if journal is not None and journal != pending:
        raise ValueError("unexpected migration marker")
    clean = migrating or journal is not None
    conflicts = []
    protected = ["plan/active", "plan/areas", "plan/archive", *MUTABLE]

    def check_links():
        for name in (*templates, MARKER, ws.PENDING, ws.META):
            path = child(root, name)
            if path.exists() and path.stat().st_nlink != 1:
                raise ValueError("conflict: hard link " + name)

    if clean:
        check_links()
        if not migrating:
            for name, data in templates.items():
                if read(root, name) != data:
                    raise ValueError("post-commit conflict: " + name)
    files = {}
    updates = {}
    if migrating:
        files[ws.PENDING] = pending
    if args.backup:
        files.update(restore(args))
    if not args.repair:
        for name in MUTABLE:
            if read(root, name) is None:
                files.setdefault(name, ws.regular(TEMPLATE / name))
    for name, data in templates.items():
        current = read(root, name)
        if args.repair and current is not None:
            if current != data:
                protected.append(name)
            continue
        if migrating and name in old["files"]:
            if current is None or (
                digest(current) != old["files"][name]
                and not (journal and current == data)
            ):
                conflicts.append(name)
            else:
                updates[name] = current
        files[name] = data
    if conflicts:
        raise ValueError("conflict: " + str(conflicts))
    if not args.repair:
        files[ws.META] = encoded(meta)
        if migrating:
            updates[ws.META] = prior

    def verify():
        if clean:
            check_links()
        if read(root, ws.META) != prior:
            raise ValueError("concurrent manifest change")
        for name, data in templates.items():
            if read(root, name) != data:
                raise ValueError("concurrent edit: " + name)
        if migrating and (
            read(root, MARKER) != marker or read(root, ws.PENDING) != pending
        ):
            raise ValueError("migration markers changed")

    apply(
        root,
        files,
        args.dry_run,
        strict=True,
        updates=updates,
        missing=[
            name
            for name in templates
            if old and read(root, name) is None and name in old["files"]
        ],
        before_commit=verify,
        info=dict(
            source=str(BASE),
            version=version,
            installed=old["workspace_version"] if old else None,
            move={},
            protected=protected,
        ),
    )
    if not args.dry_run and clean:
        if read(root, ws.META) != encoded(meta):
            raise ValueError("migration not committed")
        retire(root, ws.PENDING, digest(pending))


def main():
    p = parser()
    group = p.add_mutually_exclusive_group()
    group.add_argument("--backup", type=Path)
    for key in ("upgrade", "repair", "export"):
        group.add_argument("--" + key, action="store_true")
    for key in ("project", "source", "sha256"):
        p.add_argument("--" + key)
    p.add_argument(
        "--profile",
        choices=("auto", "general", "python"),
        default="auto",
    )
    p.add_argument("--python-kit", type=Path)
    args = p.parse_args()
    root = safe(args.target)
    if root.is_relative_to(BASE) or BASE.is_relative_to(root):
        p.error("target overlaps skill")
    if not args.backup and (args.source or args.project or args.sha256):
        p.error("missing backup")
    if args.export:
        if root.exists() and any(root.iterdir()):
            p.error("export needs an empty directory")
    elif not root.is_dir() or not any(
        child(root, f).is_file()
        for f in [
            "README.md",
            "pyproject.toml",
            "AGENTS.md",
            "plan/workspace.json",
            "go.mod",
            "Cargo.toml",
            "package.json",
            "Makefile",
        ]
    ):
        p.error("select a project root")
    with locked(root, args.dry_run):
        execute(root, args)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        sys.exit(str(exc))
