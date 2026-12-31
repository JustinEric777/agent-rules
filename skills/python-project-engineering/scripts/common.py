"""Shared, additive writes for trusted templates on Linux."""

import argparse
import json
import os
import secrets
from contextlib import contextmanager
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def parser():
    p = argparse.ArgumentParser()
    p.add_argument("--target", required=True, type=Path)
    p.add_argument("--dry-run", action="store_true")
    return p


def safe(path):
    if ".." in path.parts or path.absolute() != path.resolve():
        raise ValueError(f"unsafe path: {path}")
    return path.absolute()


def child(root, name):
    rel = Path(name)
    if not rel.parts or rel.is_absolute() or ".." in rel.parts:
        raise ValueError(name)
    return safe(root / rel)


@contextmanager
def directory(path, created):
    fd = os.open("/", os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            try:
                nxt = os.open(part, os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            except FileNotFoundError:
                os.mkdir(part, dir_fd=fd)
                nxt = os.open(part, os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                created.append((os.dup(fd), part, os.fstat(nxt)))
            os.close(fd)
            fd = nxt
        yield fd
    finally:
        os.close(fd)


def replace(parent, name, expected, data):
    tmp = ".workspace-" + secrets.token_hex(12)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(fd)
        with os.fdopen(
            os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent),
            "rb",
        ) as old:
            meta = os.fstat(old.fileno())
            if old.read() != expected or not os.path.samestat(
                meta, os.stat(name, dir_fd=parent, follow_symlinks=False)
            ):
                raise ValueError("changed during upgrade: " + name)
            os.chmod(tmp, meta.st_mode & 0o777, dir_fd=parent)
            os.replace(tmp, name, src_dir_fd=parent, dst_dir_fd=parent)
    finally:
        try:
            os.unlink(tmp, dir_fd=parent)
        except FileNotFoundError:
            pass


def apply(
    root,
    files,
    dry,
    *,
    strict=False,
    missing=(),
    updates=None,
    info=None,
    before_commit=None,
):
    root = safe(root)
    if root.exists() and not root.is_dir():
        raise ValueError(root)
    updates = updates or {}
    summary = dict(
        add=[], keep=[], update=[], conflict=[], missing=list(missing), **(info or {})
    )
    for name, data in files.items():
        path = child(root, name)
        if not path.exists():
            summary["add"].append(name)
        elif path.is_file() and path.read_bytes() == data:
            summary["keep"].append(name)
        elif name in updates and path.is_file() and path.read_bytes() == updates[name]:
            summary["update"].append(name)
        else:
            summary["conflict"].append(name)
    print(json.dumps(summary, ensure_ascii=False))
    if strict and summary["conflict"]:
        raise SystemExit("conflict: inspect the existing project first")
    if dry:
        return
    dirs = []
    written = []
    changed = []
    try:
        for name in summary["add"]:
            if name == "plan/workspace.json" and before_commit:
                before_commit()
            path = child(root, name)
            with directory(path.parent, dirs) as parent:
                fd = os.open(
                    path.name,
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                    0o644,
                    dir_fd=parent,
                )
                with os.fdopen(fd, "wb", buffering=0) as out:
                    data = files[name]
                    entry = [os.dup(parent), path.name, os.fstat(fd), b""]
                    written.append(entry)
                    n = out.write(data)
                    entry[-1] = data[:n]
                    if n != len(data):
                        raise OSError("incomplete write")
        for name in summary["update"]:
            if name == "plan/workspace.json" and before_commit:
                before_commit()
            path = child(root, name)
            with directory(path.parent, dirs) as parent:
                replace(parent, path.name, updates[name], files[name])
                changed.append((os.dup(parent), path.name, files[name], updates[name]))
    except BaseException:
        for entry in reversed(changed):
            try:
                replace(*entry)
            except (ValueError, OSError):
                pass
        for parent, name, original, data in reversed(written):
            try:
                fd = os.open(
                    name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent
                )
                with os.fdopen(fd, "rb") as f:
                    if (
                        os.path.samestat(original, os.fstat(fd))
                        and f.read(len(data) + 1) == data
                    ):
                        os.unlink(name, dir_fd=parent)
            except OSError:
                pass
        for parent, name, original in reversed(dirs):
            try:
                if os.path.samestat(
                    original, os.stat(name, dir_fd=parent, follow_symlinks=False)
                ):
                    os.rmdir(name, dir_fd=parent)
            except OSError:
                pass
        raise
    finally:
        for parent, *_ in dirs + written + changed:
            os.close(parent)
