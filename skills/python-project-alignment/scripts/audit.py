"""Read-only alignment review. Use the sibling's single import policy."""

import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def design_notes(tree, path):
    """Heuristics for a reviewer. None are boundary failures."""
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for scope in [tree, *(n for n in tree.body if isinstance(n, ast.ClassDef))]:
        label = scope.name + "." if isinstance(scope, ast.ClassDef) else ""
        groups = {}
        for node in scope.body:
            if not isinstance(node, functions) or node.name.startswith("_"):
                continue
            args = node.args.posonlyargs + node.args.args + node.args.kwonlyargs
            location = f"{path}:{node.lineno} {label}{node.name}"
            callbacks = tuple(
                sorted(
                    a.arg
                    for a in args
                    if a.annotation and "Callable" in ast.unparse(a.annotation)
                )
            )
            if len(callbacks) > 1:
                if callbacks in groups:
                    yield (
                        f"{location} 与 {groups[callbacks]} 共用回调 {', '.join(callbacks)}。核对是否属于同一资源生命周期，独立策略可继续使用函数。"
                    )
                else:
                    groups[callbacks] = location
            if (
                not node.decorator_list
                and len(node.body) == 1
                and isinstance(node.body[0], ast.Return)
            ):
                call = node.body[0].value
                names = [a.arg for a in args if a.arg not in {"self", "cls"}]
                if (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Attribute)
                    and names
                    and not call.keywords
                    and not node.args.vararg
                    and not node.args.kwarg
                    and all(isinstance(a, ast.Name) for a in call.args)
                    and names == [a.id for a in call.args]
                ):
                    yield (
                        f"{location} 原样转发参数到 {call.func.attr}。核对是否保护公开契约、事务、授权或适配边界，有职责时保留。"
                    )


def review_project(root, data):
    for name in data.get("modules", {}).values():
        path = root / name
        if (
            not path.is_relative_to(root)
            or path.resolve() != path
            or not path.is_file()
        ):
            raise ValueError("source changed during review: " + name)
        yield from design_notes(ast.parse(path.read_bytes(), name), name)


kit = Path(__file__).resolve().parents[2] / "python-project-scaffold"
script = kit / "scripts/inspect_project.py"
version = kit / "assets/VERSION"
required = Path(__file__).resolve().parents[1] / "assets/VERSION"
if (
    not version.is_file()
    or version.resolve() != version
    or not required.is_file()
    or required.resolve() != required
    or not re.fullmatch(r"\d+\.\d+\.\d+", required.read_text().strip())
    or version.read_text().strip() != required.read_text().strip()
    or not script.is_file()
    or script.resolve() != script
):
    raise SystemExit(
        "Need the matching adjacent python-project-scaffold version. Stop before apply."
    )
proc = subprocess.run(
    [sys.executable, "-I", "-B", script, *sys.argv[1:]],
    stdout=subprocess.PIPE,
    text=True,
)
if not proc.stdout.startswith("{"):
    print(proc.stdout, end="")
    raise SystemExit(proc.returncode)

data = json.loads(proc.stdout)
suggest = data.get("style", {}).get("review", []).copy()
if "modules" in data:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--target", required=True, type=Path)
    args, _ = parser.parse_known_args()
    root = args.target.absolute()
    suggest.extend(review_project(root, data))
    test_dir = root / "tests"
    checker = test_dir / "architecture/inspect_project.py"
    entrypoints = [
        f
        for f in (
            test_dir / "test_architecture.py",
            test_dir / "architecture/test_architecture.py",
        )
        if f.resolve() == f and f.is_file()
    ]
    same = None
    if checker.resolve() == checker and checker.is_file():
        same = (
            hashlib.sha256(checker.read_bytes()).digest()
            == hashlib.sha256(script.read_bytes()).digest()
        )
        if not same:
            suggest.append(
                "tests/architecture/inspect_project.py 与当前工具不同，核对版本和定制，避免直接覆盖。"
            )
    data["architecture_tests"] = {
        "candidates": [str(f.relative_to(root)) for f in entrypoints],
        "matching_snapshot": same,
        "discovery": "unverified",
    }
if not data.get("configured"):
    suggest.append(
        "Map actual packages to modules, declare domain public modules and narrow allowed before --check"
    )
data["review"] = {
    "must_fix": data.get("errors", []),
    "recommend": suggest,
    "preserve_pending_review": {
        "entries": data.get("entries", []),
        "scripts": data.get("scripts", {}),
        "ci": data.get("ci", []),
    },
    "unverified": {
        "dynamic": data.get("manual_review", []),
        "skipped": data.get("skipped", []),
        "possible_writes": data.get("possible_writes", []),
        "manual": [
            "data ownership and runtime callers",
            "contract behavior",
            "effective Ruff settings",
            "test discovery and custom dependency gates",
            "service cohesion, duplicate rules and legal state transitions",
        ],
    },
}
print(json.dumps(data, ensure_ascii=False, indent=2))
raise SystemExit(proc.returncode)
