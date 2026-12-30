"""Create an empty project's first runnable example."""

import keyword
import re
import shutil
import sys
from pathlib import Path

from common import BASE, apply, parser, safe


def main():
    p = parser()
    p.add_argument("--name", required=True)
    p.add_argument("--python", choices=["3.11", "3.12", "3.13"], required=True)
    p.add_argument("--features", default="cli,workflow")
    p.add_argument("--layout", choices=["root", "src"], default="root")
    args = p.parse_args()
    name = args.name
    pkg = name.replace("-", "_")
    if (
        not re.fullmatch("[a-z][a-z0-9]*(?:[-_][a-z0-9]+)*", name)
        or keyword.iskeyword(pkg)
        or pkg in sys.stdlib_module_names
    ):
        p.error("use a unique package name")
    features = set(args.features.split(","))
    if (
        not {"cli", "workflow"}
        <= features
        <= {"cli", "workflow", "api", "fastapi", "sqlite", "postgresql"}
        or len(features & {"api", "fastapi"}) > 1
        or len(features & {"sqlite", "postgresql"}) > 1
    ):
        p.error("expected cli,workflow plus optional api or fastapi and one database")
    root = safe(args.target)
    version = (BASE / "assets/VERSION").read_text().strip()
    marker = f"# python-project-scaffold {version} {name} {args.layout} {','.join(sorted(features))}\n"
    config = root / "pyproject.toml"
    if root.exists() and any(f.name != ".git" for f in root.iterdir()):
        if not safe(config).is_file() or not config.read_text().startswith(marker):
            p.error("existing project: audit first")
    src = args.layout == "src"
    prefix = pkg + "." if src else ""
    path = f"src/{pkg}/" if src else ""

    def template(file):
        return (BASE / "assets/project" / file).read_text().replace("@", prefix)

    deps = ["psycopg[binary]==3.3.11"] if "postgresql" in features else []
    dev = ["ruff==0.14.10", "pytest>=8"]
    if "fastapi" in features:
        deps.append("fastapi==0.141.1")
        dev.append("httpx==0.28.1")
    toml = (
        marker
        + f'''[project]
name = "{name}"
version = "0.1.0"
requires-python = ">={args.python}"
dependencies = {deps}

[dependency-groups]
dev = {dev}

[tool.pytest.ini_options]
testpaths = ["tests"]

'''
    )
    if src:
        toml += """[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
"*" = ["*.sql"]

"""
    else:
        toml += "[tool.uv]\npackage = false\n\n"
    toml += template("style.toml").replace("py312", "py" + args.python.replace(".", ""))
    toml += f'\n[tool.engineering]\nroot = "{path.rstrip("/") or "."}"\npackage = "{prefix.rstrip(".")}"\n\n[tool.engineering.allowed]\ncli = ["workflow"]\nworkflow = []\n'
    roles = ["cli", "workflow"]
    if features & {"api", "fastapi"}:
        roles.append("api")
    if features & {"sqlite", "postgresql"}:
        roles.append("db")
    listing = "".join(f'{k} = "{k}"\n' for k in roles)
    toml = toml.replace(
        "[tool.engineering.allowed]",
        "public = []\n\n[tool.engineering.modules]\n"
        + listing
        + "\n[tool.engineering.allowed]",
    )
    files = {}

    def module(rel, text):
        files[path + rel] = text
        for parent in Path(rel).parents:
            if parent.parts:
                files[path + str(parent) + "/__init__.py"] = ""

    if src:
        files[path + "__init__.py"] = ""
    module("cli/command.py", template("command.py.in"))
    module("workflow/labels.py", template("labels.py.in"))
    if "api" in features:
        module("api/router.py", template("router.py.in"))
        module("api/handler/labels.py", template("handler.py.in"))
        toml += 'api = ["workflow"]\n'
        files["docs/api.md"] = (
            f"# HTTP\n\nWSGI `{prefix}api.router:application`。GET /label?label=a 返回纯文本。空值返回 400。\n"
        )
    if "fastapi" in features:
        for item in ("router", "request", "handler", "response"):
            rel = "router.py" if item == "router" else f"{item}/labels.py"
            module("api/" + rel, template(f"fast_{item}.py.in"))
        toml += 'api = ["workflow"]\n'
        files["docs/api.md"] = (
            f"# HTTP\n\nFastAPI `{prefix}api.router:app`。POST /label 接收 JSON 字段 label，成功返回去空白的 label，缺失或空值返回 422，全空白返回 400。\n"
        )
    for engine in features & {"sqlite", "postgresql"}:
        toml += "db = []\n"
        db = safe(BASE.parent / "python-db-engineering/assets" / engine)
        for part in ("connection.py", "repository.py", "schema.py", "schema.sql"):
            f = safe(db / part)
            if not f.is_file():
                p.error(f"missing python-db-engineering asset {f}")
            module("db/" + f.name, f.read_text())
        files["docs/database.md"] = (
            f"# {engine}\n\n独立样例。装配层显式传入数据库路径或测试 DSN。建表和事务由调用方控制。默认 CLI 不写库。\n"
        )
    responsibilities = {
        "cli": "命令参数、错误映射和退出码",
        "workflow": "用例顺序与事务范围",
        "api": "HTTP 路由和协议映射",
        "db": "连接、schema 与仓储",
    }
    locations = "\n".join(
        f"| `{path}{role}/` | {responsibilities[role]} |" for role in roles
    )
    architecture = (BASE / "references/architecture.md").read_text()
    tree = "\n".join(
        f"- `{name}`"
        for name in sorted(files)
        if name.endswith(".py") and not name.endswith("__init__.py")
    )
    files.update(
        {
            "README.md": f'# {name}\n\n示例链为标签去空白。按实际业务替换。\n\n```bash\nuv sync --group dev\nuv run python -m {prefix}cli.command " demo "\nuv run python -m unittest discover -s tests\nuv run ruff format --check .\nuv run ruff check .\n```\n\n默认测试已包含架构检查。单独排查可用 `uv run python -I -B tests/architecture/inspect_project.py --target . --check`。检查器随源码独立运行，来源是同版 scaffold/scripts/inspect_project.py。增加第二项业务先查 docs/module-boundaries.md，复用原领域规则，跨域经公开契约，再登记角色、依赖与写入方。\n',
            "AGENTS.md": (BASE / "assets/project/agents.md")
            .read_text()
            .replace("{map}", locations),
            "docs/code-design.md": (BASE / "references/code-design.md").read_text(),
            "tests/test_architecture.py": template("test_architecture.py.in"),
            "docs/architecture.md": architecture
            + f"\n## 当前源码入口\n\n生成基线 {version}，Python {args.python}。下方是实际项目路径，上方表格说明按需选择的角色。\n\n{tree}\n",
            "docs/module-boundaries.md": (
                BASE / "references/module-boundaries.md"
            ).read_text(),
            "docs/coding-style.md": (BASE / "references/coding-style.md").read_text(),
            "tests/architecture/inspect_project.py": (
                BASE / "scripts/inspect_project.py"
            ).read_text(),
            "pyproject.toml": toml,
            ".editorconfig": template("editorconfig"),
            "tests/test_cli.py": template("test.py.in"),
            ".gitignore": ".venv/\n__pycache__/\n.ruff_cache/\n*.egg-info/\n.pytest_cache/\n/plan/\n/.agents/\n/.codex/\n",
        }
    )
    apply(
        root,
        {k: v.encode() for k, v in files.items()},
        args.dry_run,
        strict=True,
        info={"version": version, "features": sorted(features)},
        missing=[n for n in ["uv", "ruff"] if not shutil.which(n)],
    )


if __name__ == "__main__":
    main()
