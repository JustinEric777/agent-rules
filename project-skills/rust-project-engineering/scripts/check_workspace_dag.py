#!/usr/bin/env python3
"""Offline Cargo workspace DAG, domain-purity, single-owner driver & unsafe gate."""

import argparse
import json
import re
import tomllib
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

DEFAULT_DOMAIN_FORBIDDEN = {
    "axum",
    "actix-web",
    "rocket",
    "warp",
    "tokio",
    "sqlx",
    "rusqlite",
    "diesel",
    "sea-orm",
    "reqwest",
    "ort",
}

UNSAFE_RE = re.compile(r"\bunsafe\s*(?:\{|fn\b|trait\b|impl\b|extern\b)")
PANIC_RE = re.compile(r"(?:\.unwrap\s*\(|\.expect\s*\(|\bpanic!\s*\()")
CFG_TEST_RE = re.compile(r"#\s*\[\s*cfg\s*\(\s*test\s*\)\s*\]")


def safe_dir(path: Path) -> Path:
    resolved = path.resolve()
    if path.is_symlink() or not resolved.is_dir():
        raise ValueError(f"unsafe or missing directory: {path}")
    return resolved


def expand_members(root: Path, patterns: list[str]) -> list[Path]:
    dirs: list[Path] = []
    seen: set[Path] = set()
    for pat in patterns:
        if not isinstance(pat, str) or not pat or Path(pat).is_absolute():
            raise ValueError(f"invalid workspace member pattern: {pat!r}")
        if ".." in Path(pat).parts:
            raise ValueError(f"escaping workspace member pattern: {pat!r}")
        matches = (
            sorted(root.glob(pat)) if any(c in pat for c in "*?[") else [root / pat]
        )
        for candidate in matches:
            if candidate.is_symlink() or not candidate.is_dir():
                continue
            resolved = candidate.resolve()
            if not resolved.is_relative_to(root):
                raise ValueError(f"workspace member escapes root: {candidate}")
            if (resolved / "Cargo.toml").is_file() and resolved not in seen:
                seen.add(resolved)
                dirs.append(resolved)
    return dirs


def collect_deps(manifest: dict) -> set[str]:
    deps: set[str] = set()
    for section in ("dependencies", "build-dependencies"):
        table = manifest.get(section, {})
        if isinstance(table, dict):
            for key, val in table.items():
                if isinstance(val, dict) and isinstance(val.get("package"), str):
                    deps.add(val["package"])
                else:
                    deps.add(key)
    for target_cfg in manifest.get("target", {}).values():
        if isinstance(target_cfg, dict):
            deps.update(collect_deps(target_cfg))
    return deps


def strip_comments_and_tests(source: str) -> list[tuple[int, str]]:
    """Return production (lineno, line) pairs without comments or #[cfg(test)]."""
    cleaned = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), source)
    out: list[tuple[int, str]] = []
    in_test_mod = False
    brace_depth = 0
    pending_test = False
    for lineno, raw in enumerate(cleaned.splitlines(), 1):
        line = re.sub(r"//.*$", "", raw)
        if CFG_TEST_RE.search(line):
            pending_test = True
            continue
        if pending_test:
            if "{" in line:
                in_test_mod = True
                brace_depth = line.count("{") - line.count("}")
                pending_test = False
                if brace_depth <= 0:
                    in_test_mod = False
                continue
            if ";" in line:
                pending_test = False
                continue
            continue
        if in_test_mod:
            brace_depth += line.count("{") - line.count("}")
            if brace_depth <= 0:
                in_test_mod = False
            continue
        out.append((lineno, line))
    return out


def transitive_deps(
    start: str, local_edges: dict[str, set[str]], ext_deps: dict[str, set[str]]
) -> set[str]:
    visited: set[str] = set()
    stack = [start]
    found: set[str] = set()
    while stack:
        cur = stack.pop()
        if cur in visited:
            continue
        visited.add(cur)
        found.update(ext_deps.get(cur, set()))
        for nxt in local_edges.get(cur, set()):
            if nxt not in visited:
                stack.append(nxt)
    return found


def check_workspace(root: Path, check_panics_flag: bool = False) -> dict:
    root = safe_dir(root)
    cargo_toml = root / "Cargo.toml"
    if cargo_toml.is_symlink() or not cargo_toml.is_file():
        raise ValueError(f"missing root Cargo.toml in {root}")
    root_doc = tomllib.loads(cargo_toml.read_text(encoding="utf-8"))
    ws = root_doc.get("workspace")
    if not isinstance(ws, dict) or not isinstance(ws.get("members"), list):
        raise ValueError("root Cargo.toml must define [workspace].members")

    policy = ws.get("metadata", {}).get("engineering", {})
    if not isinstance(policy, dict):
        raise ValueError("invalid [workspace.metadata.engineering]")

    member_dirs = expand_members(root, ws["members"])
    crates: dict[str, Path] = {}
    all_deps: dict[str, set[str]] = {}
    errors: list[str] = []

    for mdir in member_dirs:
        doc = tomllib.loads((mdir / "Cargo.toml").read_text(encoding="utf-8"))
        pkg = doc.get("package", {})
        name = pkg.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"{mdir.relative_to(root)}: missing package.name")
            continue
        if name in crates:
            errors.append(f"duplicate workspace crate: {name}")
            continue
        crates[name] = mdir
        all_deps[name] = collect_deps(doc)

    if not crates:
        errors.append("no workspace crates discovered")

    local_edges: dict[str, set[str]] = {c: set() for c in crates}
    ext_deps: dict[str, set[str]] = {c: set() for c in crates}
    for name, deps in all_deps.items():
        for dep in deps:
            if dep in crates:
                local_edges[name].add(dep)
            else:
                ext_deps[name].add(dep)

    # 1. Crate-level DAG check
    cycles: list[str] = []
    try:
        TopologicalSorter(local_edges).prepare()
    except CycleError as exc:
        chain = " -> ".join(exc.args[1])
        cycles.append(chain)
        errors.append(f"crate dependency cycle: {chain}")

    # 2. Explicit allowed whitelist check
    allowed = policy.get("allowed")
    if allowed is not None:
        if not isinstance(allowed, dict):
            errors.append("invalid engineering.allowed table")
        else:
            for crate in sorted(crates):
                if crate not in allowed:
                    errors.append(f"unregistered workspace crate: {crate}")
            for crate, targets in allowed.items():
                if crate not in crates:
                    errors.append(f"obsolete crate in allowed: {crate}")
                    continue
                if not isinstance(targets, list):
                    errors.append(f"invalid allowed list for {crate}")
                    continue
                for dep in sorted(local_edges[crate]):
                    if dep not in targets:
                        errors.append(f"forbidden crate dependency: {crate} -> {dep}")

    # 3. Domain crate purity (direct + transitive external deps)
    domain_crates = set(policy.get("domain_crates", []))
    if not domain_crates:
        domain_crates = {c for c in crates if "domain" in c.split("-")}
    domain_forbidden = set(
        policy.get("domain_forbidden_deps", DEFAULT_DOMAIN_FORBIDDEN)
    )
    for dom in sorted(domain_crates):
        if dom not in crates:
            errors.append(f"unknown domain crate: {dom}")
            continue
        reached = transitive_deps(dom, local_edges, ext_deps)
        for bad in sorted(reached & domain_forbidden):
            errors.append(f"domain crate {dom} transitively depends on {bad}")

    # 4. Single-owner external dependencies
    single_owners = policy.get("single_owner_deps", {})
    if isinstance(single_owners, dict):
        for dep_name, owners in single_owners.items():
            if not isinstance(owners, list):
                errors.append(f"invalid single_owner_deps for {dep_name}")
                continue
            owner_set = set(owners)
            for crate, deps in ext_deps.items():
                if dep_name in deps and crate not in owner_set:
                    allowed_owners = sorted(owner_set)
                    errors.append(
                        f"{crate} depends on {dep_name}, restricted to {allowed_owners}"
                    )

    # 5. Source scan: unsafe boundary & optional prod panic check
    unsafe_allowed = set(policy.get("unsafe_allowed_crates", []))
    forbid_panics = (
        bool(policy.get("forbid_panics_in_prod", False)) or check_panics_flag
    )
    for crate, mdir in sorted(crates.items()):
        src_dir = mdir / "src"
        if not src_dir.is_dir() or src_dir.is_symlink():
            continue
        for rs in sorted(src_dir.rglob("*.rs")):
            if rs.is_symlink() or not rs.is_file():
                continue
            rel = rs.relative_to(root).as_posix()
            prod_lines = strip_comments_and_tests(rs.read_text(encoding="utf-8"))
            for lineno, line in prod_lines:
                if crate not in unsafe_allowed and UNSAFE_RE.search(line):
                    errors.append(f"{rel}:{lineno} unsafe code outside allowed crates")
                if forbid_panics and PANIC_RE.search(line):
                    errors.append(f"{rel}:{lineno} unwrap/expect/panic in production")

    return {
        "workspace": str(root),
        "crates": sorted(crates),
        "local_edges": {k: sorted(v) for k, v in sorted(local_edges.items()) if v},
        "external_deps": {k: sorted(v) for k, v in sorted(ext_deps.items()) if v},
        "cycles": cycles,
        "errors": errors,
        "ok": not errors,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--check-panics", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = check_workspace(args.root, check_panics_flag=args.check_panics)
    except (ValueError, OSError, tomllib.TOMLDecodeError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
