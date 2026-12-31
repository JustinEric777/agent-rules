"""Offline import graph for local Python sources. Never execute target code."""

import argparse
import ast
import json
import os
import re
import sys
import tomllib
from collections import deque
from graphlib import CycleError, TopologicalSorter
from importlib.util import resolve_name
from pathlib import Path

SKIP = {
    "build",
    "dist",
    "storage",
    "test-data",
    "logs",
    "node_modules",
    "archive",
    "venv",
    "verification",
    "tests",
    "__pycache__",
    "plan",
    "site-packages",
    "output",
}


def sources(root, include, exclude, skipped=None):
    def selected(d):
        path = Path(directory) / d
        rel = path.relative_to(root)
        if d in {
            "archive",
            "__pycache__",
            "site-packages",
            "venv",
            "node_modules",
        } or any(rel.is_relative_to(x) for x in exclude):
            return False
        if d not in SKIP:
            return True
        return any(rel.is_relative_to(x) or x.is_relative_to(rel) for x in include)

    for directory, dirs, files in os.walk(root, followlinks=False):
        original = set(dirs)
        dirs[:] = sorted(
            d
            for d in dirs
            if selected(d)
            and not d.startswith(".")
            and not d.endswith(".egg-info")
            and not (Path(directory) / d).is_symlink()
            and not (Path(directory) / d / "pyvenv.cfg").exists()
        )
        if skipped is not None:
            folder = Path(directory)
            omitted = sorted(original - set(dirs))
            skipped.extend(str((folder / d).relative_to(root)) for d in omitted)
        for name in sorted(files):
            path = Path(directory) / name
            if (
                not any(path.relative_to(root).is_relative_to(x) for x in exclude)
                and name.endswith(".py")
                and not path.is_symlink()
                and path.is_file()
            ):
                yield path


def imports(tree, package):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield node.lineno, alias.name
        if isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            try:
                base = resolve_name(module, package)
            except (ValueError, ImportError):
                yield node.lineno, "!" + module
                continue
            for alias in node.names:
                yield node.lineno, base + "." + alias.name


# A project may narrow these directions, never grant another direction.
BASE = {"schemas", "utils", "logging"}
POLICY = {
    "api": BASE | {"workflow", "bootstrap", "task", "config"},
    "sdk_entry": BASE | {"workflow", "config", "ai_pipeline"},
    "cli": BASE | {"workflow", "bootstrap", "config"},
    "entry": {"cli", "api", "sdk_entry"},
    "bootstrap": BASE
    | {"db", "store", "config", "workflow", "domain", "task", "ai_pipeline"},
    "workflow": BASE | {"domain", "task", "config", "ai_pipeline"},
    "domain": BASE | {"domain", "task"},
    "ai_pipeline": BASE | {"ai_model", "config"},
    "ai_model": BASE | {"config"},
    "db": BASE | {"domain", "config", "task"},
    "store": BASE | {"domain", "config"},
    "config": {"schemas", "utils"},
    "task": BASE,
    "logging": {"config", "schemas", "utils"},
    "schemas": set(),
    "utils": set(),
}
DRIVERS = {"sqlite3", "psycopg", "psycopg2", "asyncpg", "sqlalchemy", "aiosqlite"}
SQL_WRITES = {"execute", "executemany", "commit"}


def role(value):
    return value.partition(":")[0]


def strings(values):
    return isinstance(values, list) and all(isinstance(v, str) for v in values)


def scope(name, key):
    return name == key or name.startswith(key + ".")


def is_public_dunder(name):
    return (
        len(name) > 4
        and name.startswith("__")
        and name.endswith("__")
        and not name[2:-2].startswith("_")
        and not name[2:-2].endswith("_")
    )


def has_private_or_wildcard(raw, module):
    if any(k.startswith("_") or k == "*" for k in module.split(".")):
        return True
    if raw == module:
        return False
    suffix = raw.removeprefix(module + ".")
    return any(
        k == "*" or (k.startswith("_") and not is_public_dunder(k))
        for k in suffix.split(".")
    )


def parse_source(path, file, minimum):
    try:
        return ast.parse(path.read_bytes(), file)
    except SyntaxError as exc:
        match = re.search(r">=\s*3\.(\d+)", minimum or "")
        if match and sys.version_info < (3, int(match[1])):
            cur = f"{sys.version_info.major}.{sys.version_info.minor}"
            raise SyntaxError(
                f"{exc} (interpreter Python {cur} < requires-python {minimum}; "
                "use project .venv/bin/python)"
            ) from None
        raise


def style(root, project):
    tool = project.get("tool", {})
    settings = tool.get("ruff", {})
    minimum = project.get("project", {}).get("requires-python", "")
    target = re.search(r">=\s*3\.(\d+)", minimum)
    expected = "py3" + target[1] if target else None
    flags = []
    if not expected or settings.get("target-version") != expected:
        flags.append("target-version / minimum Python")
    if settings.get("line-length") != 88:
        flags.append("line-length")
    if settings.get("format", {}).get("quote-style") != "double":
        flags.append("quote-style")
    if set(settings.get("lint", {}).get("select", [])) != {"E4", "E7", "E9", "F", "I"}:
        flags.append("lint.select")
    dev = project.get("dependency-groups", {}).get("dev", [])
    if "ruff==0.14.10" not in dev:
        flags.append("check Ruff pin")
    editor = root / ".editorconfig"
    lines = (
        editor.read_text().replace(" ", "").splitlines()
        if editor.is_file() and not editor.is_symlink()
        else []
    )
    for item in (
        "indent_size=4",
        "indent_style=space",
        "charset=utf-8",
        "end_of_line=lf",
        "max_line_length=88",
    ):
        if item not in lines:
            flags.append("editorconfig " + item)
    external = [n for n in ("ruff.toml", ".ruff.toml") if (root / n).is_file()]
    if external or "extend" in settings:
        flags.append("check effective override")
    keys = ("target-version", "line-length")
    return dict(
        ruff={key: settings[key] for key in keys if key in settings},
        editor=editor.is_file(),
        other=external,
        review=flags,
    )


def explicit_write(call, op):
    if op in {"write_text", "write_bytes", "unlink", "commit", "executemany"}:
        return True
    if op == "open":
        mode = next((arg.value for arg in call.keywords if arg.arg == "mode"), None)
        if mode is None and call.args:
            mode = (
                call.args[1]
                if len(call.args) > 1
                else call.args[0]
                if isinstance(call.func, ast.Attribute)
                else None
            )
        return (
            isinstance(mode, ast.Constant)
            and isinstance(mode.value, str)
            and bool(re.fullmatch("[rwaxbt+]+", mode.value))
            and bool(set(mode.value) & set("wax+"))
        )
    if op == "execute" and call.args:
        sql = call.args[0]
        return (
            isinstance(sql, ast.Constant)
            and isinstance(sql.value, str)
            and bool(
                re.match(
                    r"\s*(INSERT|UPDATE|DELETE|REPLACE|DROP|ALTER|CREATE)\b",
                    sql.value,
                    re.I,
                )
            )
        )
    return False


def dotted(value):
    return (
        isinstance(value, str)
        and bool(value)
        and all(k.isidentifier() for k in value.split("."))
    )


def validate_rule_map(mapping, label, modules, errors, *, require_owner_mod=False):
    if not isinstance(mapping, dict):
        raise ValueError(f"invalid {label}")
    clean = {}
    for key, values in mapping.items():
        if not dotted(key) or not strings(values) or not values:
            errors.append(f"invalid {label} for {key}")
            continue
        if require_owner_mod:
            if not any(v in modules for v in values) or any(
                v not in modules for v in values
            ):
                errors.append(f"invalid {label} target for {key}")
                continue
        else:
            if not any(scope(m, key) for m in modules):
                errors.append(f"unknown {label} package {key}")
                continue
            if any(not dotted(v) for v in values):
                errors.append(f"invalid {label} limit for {key}")
                continue
        clean[key] = list(values)
    return clean


def restricted_paths(policy, targets, modules, errors):
    """Find one shortest static import path per forbidden prefix and entry."""
    if not isinstance(policy, dict):
        raise ValueError("invalid entry_forbidden")
    for entry, limits in policy.items():
        if entry not in modules or not entry or not strings(limits) or not limits:
            errors.append(f"invalid entry_forbidden for {entry}")
            continue
        if any(not all(k.isidentifier() for k in x.split(".")) for x in limits):
            errors.append(f"invalid forbidden prefix for {entry}")
            continue
        pending = deque([(entry, ())])
        visited = set()
        remaining = set(limits)
        while pending and remaining:
            current, chain = pending.popleft()
            if current in visited:
                continue
            visited.add(current)
            for target, location in targets[current]:
                route = (*chain, location)
                for limit in sorted(remaining):
                    if scope(target, limit):
                        path = " | ".join(route)
                        errors.append(f"entry {entry} reaches {limit}: {path}")
                        remaining.remove(limit)
                if target in modules and target not in visited:
                    pending.append((target, route))


def cycle_path(graph, origins):
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as exc:
        start = exc.args[1][0]
        queue = deque([start])
        previous = {start: None}
        while queue:
            node = queue.popleft()
            for target in sorted(graph[node]):
                if target == start:
                    route = [origins[node, start]]
                    while node != start:
                        parent = previous[node]
                        route.append(origins[parent, node])
                        node = parent
                    return " | ".join(reversed(route))
                if target not in previous:
                    previous[target] = node
                    queue.append(target)
    return None


def inspect(root):
    if not root.is_dir() or root.absolute() != root.resolve() or ".." in root.parts:
        raise ValueError("unsafe target")
    cfg = root / "pyproject.toml"
    if cfg.is_symlink():
        raise ValueError("unsafe project config")
    project = tomllib.loads(cfg.read_text()) if cfg.is_file() else {}
    tool = project.get("tool", {})
    rules = tool.get("engineering", {})
    allowed = rules.get("allowed", {})
    base = root / rules.get("root", "src" if (root / "src").is_dir() else ".")
    if (
        not base.is_dir()
        or base.absolute() != base.resolve()
        or not base.resolve().is_relative_to(root.resolve())
    ):
        raise ValueError("unsafe source root")
    prefix = rules.get("package", "")
    if not rules and base != root:
        packages = [
            p
            for p in base.iterdir()
            if p.is_dir()
            and not p.is_symlink()
            and p.name not in SKIP
            and not p.name.startswith(".")
        ]
        if len(packages) == 1 and not list(base.glob("*.py")):
            base = packages[0]
            prefix = base.name
    modules = {}

    def invalid_path(x):
        if not isinstance(x, str) or not x:
            return True
        return Path(x).is_absolute() or ".." in Path(x).parts

    def paths(key):
        values = rules.get(key, [])
        if not isinstance(values, list) or any(map(invalid_path, values)):
            raise ValueError(f"invalid {key}")
        return [Path(x) for x in values]

    skipped = []
    for f in sources(base, paths("include"), paths("exclude"), skipped):
        name = f.relative_to(base).with_suffix("").parts
        key = ".".join(name[:-1] if name[-1] == "__init__" else name)
        if key in modules:
            raise ValueError(f"ambiguous module: {key}")
        modules[key] = f
    configured = bool(allowed and rules.get("modules"))
    registry = rules.get("modules", {})
    public = rules.get("public", [])
    mappings = isinstance(registry, dict) and isinstance(allowed, dict)
    if not mappings or not strings(public):
        raise ValueError("invalid modules, allowed or public")
    if not all(isinstance(v, str) for v in registry.values()) or not all(
        strings(v) for v in allowed.values()
    ):
        raise ValueError("invalid module role or dependency list")
    top = {m.split(".")[0] for m in modules if m}

    def owner(m):
        return next((k for k in keys if scope(m, k)), m.partition(".")[0])

    keys = sorted(registry, key=len, reverse=True)
    errors = []
    edges = {m: set() for m in modules}
    if not configured:
        errors.append("missing modules/allowed: audit first")
    if set(allowed) != set(registry):
        errors.append("modules and allowed must match")
    if set(rules) - {
        "modules",
        "public",
        "allowed",
        "root",
        "package",
        "include",
        "exclude",
        "entry_forbidden",
        "single_owner_imports",
        "isolated_packages",
    }:
        errors.append("unknown engineering settings")
    if prefix and (
        not all(k.isidentifier() for k in prefix.split("."))
        or base.parts[-len(prefix.split(".")) :] != tuple(prefix.split("."))
    ):
        errors.append("invalid package prefix")
    if prefix and base not in {
        root / "src" / Path(*prefix.split(".")),
        root / Path(*prefix.split(".")),
    }:
        errors.append("unexpected package root")
    if not prefix and base != root and base != root / "src":
        errors.append("review source root and package")
    excluded = paths("exclude")
    for rel in skipped:
        folder = base / rel
        if (
            folder.name in {"storage", "output", "logs"}
            and not folder.is_symlink()
            and any(folder.glob("*.py"))
        ):
            errors.append(f"{rel}: skipped Python directory, review include")
    for f in sources(base, paths("include"), []) if excluded else []:
        if any(f.relative_to(base).is_relative_to(ex) for ex in excluded):
            errors.append(f"{f.relative_to(root)}: excluded Python source")
    roles = {k: role(v) for k, v in registry.items()}
    for k, v in registry.items():
        r = roles[k]
        if not any(owner(m) == k for m in modules):
            errors.append(f"empty owner {k}")
        valid = all(x.isidentifier() for x in k.split("."))
        if not valid or not any(scope(m, k) for m in modules):
            errors.append(f"unknown module {k}")
        if (
            r not in POLICY
            or (r == "domain" and not v.removeprefix("domain:").isidentifier())
            or (r == "domain") != (":" in v)
        ):
            errors.append(f"{k}: invalid role {v}")
        reserved = k.partition(".")[0]
        subroles = {"api": {"sdk_entry"}}
        if (
            reserved in POLICY
            and reserved != r
            and not ("." in k and r in subroles.get(reserved, set()))
        ):
            errors.append(f"{k}: reserved role {reserved}")
        for dst in allowed.get(k, []):
            if dst not in roles:
                errors.append(f"{k}: unknown target {dst}")
            elif dst == k or roles[dst] not in POLICY.get(r, set()):
                errors.append(f"{k} -> {dst}: forbidden role direction")
    public_exact = set()
    public_prefixes = set()
    for mod in public:
        if mod.endswith(".*"):
            base_pub = mod.removesuffix(".*")
            if (
                not dotted(base_pub)
                or not any(scope(m, base_pub) for m in modules)
                or roles.get(owner(base_pub)) != "domain"
                or any(x.startswith("_") for x in base_pub.split("."))
            ):
                errors.append("invalid public module " + mod)
            else:
                public_prefixes.add(base_pub)
        elif (
            mod not in modules
            or roles.get(owner(mod)) != "domain"
            or any(x.startswith("_") for x in mod.split("."))
        ):
            errors.append("invalid public module " + mod)
        else:
            public_exact.add(mod)

    def is_public_domain(mod):
        return mod in public_exact or any(scope(mod, p) for p in public_prefixes)

    single_owners = validate_rule_map(
        rules.get("single_owner_imports", {}),
        "single_owner_imports",
        modules,
        errors,
        require_owner_mod=True,
    )
    isolated = validate_rule_map(
        rules.get("isolated_packages", {}),
        "isolated_packages",
        modules,
        errors,
    )
    layers = {owner(m): set() for m in modules}
    contexts = {v: set() for v in registry.values() if v.startswith("domain:")}
    writes = []
    review = []
    callers = {m: set() for m in modules}
    origins = {}
    owner_sources = {}
    domain_sources = {}
    package_edges = {k: set() for k in top}
    package_sources = {}
    targets = {k: [] for k in modules}
    entries = []
    minimum = project.get("project", {}).get("requires-python", "")
    for m, path in modules.items():
        src = owner(m)
        r = roles.get(src)
        file = str(path.relative_to(root))
        if src and src not in registry:
            errors.append(f"{file}: unregistered {src}")
        tree = parse_source(path, file, minimum)
        if not m and any(
            not isinstance(n, ast.Expr)
            or not isinstance(n.value, ast.Constant)
            or not isinstance(n.value.value, str)
            for n in tree.body
        ):
            errors.append(file + ": keep package initializer inert")
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                op = getattr(n.func, "attr", getattr(n.func, "id", ""))
                if op in {
                    "execute",
                    "executemany",
                    "commit",
                    "open",
                    "write_text",
                    "write_bytes",
                    "unlink",
                    "replace",
                    "save",
                    "add",
                }:
                    writes.append(f"{file}:{n.lineno} {op} ({src})")
                    if explicit_write(n, op):
                        bad_sql = op in SQL_WRITES and r != "db"
                        bad_file = op not in SQL_WRITES and r not in {
                            "db",
                            "store",
                            "cli",
                            "entry",
                        }
                        if bad_sql or bad_file:
                            message = f"direct write {op} outside adapter"
                            errors.append(f"{file}:{n.lineno} {message}")
                        elif op not in SQL_WRITES and r in {"cli", "entry"}:
                            review.append(f"{file}:{n.lineno} file write {op} in {r}")
                if op in {"import_module", "__import__"}:
                    review.append(f"{file}:{n.lineno} dynamic import")
                    dyn_key = (
                        "importlib.import_module"
                        if op == "import_module"
                        else "__import__"
                    )
                    allowed_dyn = single_owners.get(dyn_key)
                    if allowed_dyn and m not in allowed_dyn:
                        owners_str = ", ".join(allowed_dyn)
                        errors.append(
                            f"{file}:{n.lineno} -> {dyn_key} restricted to {owners_str}"
                        )
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
                node.name in ("main", "application", "app") or node.decorator_list
            ):
                entries.append(f"{file}:{node.lineno} {node.name}")
        package = m if path.name == "__init__.py" else m.rpartition(".")[0]
        # Importing a child also executes its parent package initializers.
        parent = m.rpartition(".")[0]
        while parent:
            if parent in modules:
                targets[m].append((parent, f"{file} loads {parent}"))
            parent = parent.rpartition(".")[0]
        protocols = ("api.request", "api.response", "api.middleware")
        protocol = any(scope(m, section) for section in protocols)
        for line, target in imports(tree, ".".join(filter(None, [prefix, package]))):
            location = f"{file}:{line} -> {target}"
            if target.startswith("!"):
                errors.append(location + " invalid relative import")
                continue
            if target.partition(".")[0] in DRIVERS and r != "db":
                errors.append(location + " driver outside db")
            if target.partition(".")[0] in {
                "fastapi",
                "flask",
                "django",
                "argparse",
                "click",
                "typer",
            } and r in {"workflow", "domain", "schemas", "utils"}:
                errors.append(location + " framework in core")
            local = target.removeprefix(prefix + ".") if prefix else target
            targets[m].append((local, location))
            for key, allowed_mods in single_owners.items():
                if (scope(target, key) or scope(local, key)) and m not in allowed_mods:
                    owners_str = ", ".join(allowed_mods)
                    errors.append(f"{location} restricted to {owners_str}")
            for pkg, limits in isolated.items():
                if scope(m, pkg):
                    for limit in limits:
                        if scope(target, limit) or scope(local, limit):
                            errors.append(
                                f"{location} isolated package {pkg} "
                                f"cannot import {limit}"
                            )
            if prefix and not scope(target, prefix):
                if target.partition(".")[0] in top:
                    errors.append(location + " missing package prefix")
                continue
            raw = local
            head = raw.partition(".")[0]
            if head not in top:
                if (
                    prefix
                    or head in registry
                    or (head in POLICY and head not in sys.stdlib_module_names)
                ):
                    errors.append(location + " unknown local module")
                continue
            t = raw
            while t and t not in modules:
                t = t.rpartition(".")[0]
            if not t:
                errors.append(location + " unknown local module")
                continue
            if t != raw:
                targets[m].append((t, location))
            left, right = m.partition(".")[0], t.partition(".")[0]
            if left and right and left != right:
                package_edges[left].add(right)
                package_sources[left, right] = location
            dst = owner(t)
            if t != m:
                edges[m].add(t)
                callers[t].add(m)
                origins[m, t] = location
            if src != dst:
                layers[src].add(dst)
                owner_sources[src, dst] = location
                permitted = POLICY.get(r, set())
                if dst not in allowed.get(src, []) or roles.get(dst) not in permitted:
                    errors.append(f"{location} forbidden dependency {src} -> {dst}")
                if has_private_or_wildcard(raw, t):
                    errors.append(location + " private or wildcard import")
                if roles.get(dst) == "domain" and registry.get(src) != registry[dst]:
                    if not is_public_domain(t):
                        errors.append(location + " not a public domain contract")
                    if r == "domain":
                        a, b = registry[src], registry[dst]
                        contexts[a].add(b)
                        domain_sources[a, b] = location
            if protocol and roles.get(dst) in {"workflow", "bootstrap"}:
                errors.append(location + " protocol cannot run a use case")
            if scope(m, "api.handler") and roles.get(dst) == "bootstrap":
                errors.append(location + " handler must receive dependencies")
            if protocol and scope(raw, "api.handler"):
                errors.append(location + " protocol depends on handler")
    restricted_paths(rules.get("entry_forbidden", {}), targets, modules, errors)
    graphs = {
        "file": (edges, origins),
        "package": (package_edges, package_sources),
        "owner": (layers, owner_sources),
        "context": (contexts, domain_sources),
    }
    cycles = {}
    for label, (graph, sources_by_edge) in graphs.items():
        if path_info := cycle_path(graph, sources_by_edge):
            cycles[label] = path_info
            errors.append(f"{label} cycle: {path_info}")
    if not modules:
        errors.append("no Python modules")
    return dict(
        source=str(base.relative_to(root)),
        package=prefix,
        entries=entries,
        modules={m: str(f.relative_to(root)) for m, f in modules.items()},
        imports={k: sorted(v) for k, v in edges.items() if v},
        tools=sorted(tool),
        tests=(root / "tests").is_dir(),
        scripts=project.get("project", {}).get("scripts", {}),
        configured=configured,
        roles=registry,
        public=public,
        allowed=allowed,
        callers={k: sorted(v) for k, v in callers.items() if v},
        possible_writes=writes,
        manual_review=review,
        style=style(root, project),
        ci=[
            str(x)
            for x in (".github/workflows", ".gitlab-ci.yml", "Jenkinsfile")
            if (root / x).exists()
        ],
        excluded=[str(x) for x in excluded],
        skipped=skipped,
        cycles=cycles,
        errors=errors,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--target", type=Path, required=True)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    try:
        result = inspect(args.target)
    except (ValueError, OSError, TypeError, AttributeError, SyntaxError) as err:
        print(json.dumps(dict(configured=False, errors=[str(err)])))
        raise SystemExit(2) from err
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.check and (not result["configured"] or result["errors"]):
        raise SystemExit(1)
