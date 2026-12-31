"""Install user skills by default or selected optional skills into a project."""

import argparse
import ast
import fcntl
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parent / "skills"
SKILLS = (
    "engineering-workspace",
    "python-project-engineering",
    "go-project-engineering",
    "rust-project-engineering",
    "karpathy-guidelines",
    "project-doc-creator",
)
WORKSPACE_SKILL = "engineering-workspace"
VERSIONED_SKILLS = (
    "engineering-workspace",
    "python-project-engineering",
)
RETIRED_USER_SKILLS = (
    "python-project-scaffold",
    "python-project-alignment",
    "python-db-engineering",
    "pyinstaller-packaging",
)
PROJECT_SKILLS = (
    "ai-model-inference",
    "ui-polish-system",
    "frontend-engineering",
    "pyinstaller-packaging",
)
PROMOTED_PROJECT_SKILLS = (
    "go-project-engineering",
    "rust-project-engineering",
)
CATALOG = {"skills": SKILLS, "project-skills": PROJECT_SKILLS}
CACHE = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
STATE = ".agent-rules.json"


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def directory(path):
    ensure(path.resolve() == path and not path.is_symlink(), f"拒绝链接路径 {path}")
    if path.exists():
        ensure(path.is_dir(), f"需要目录 {path}")


def regular(path):
    ensure(
        not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
        f"需要独立的普通文件 {path}",
    )
    return path.read_bytes()


# One reviewed path list serves both offline installs and repository checks.
ROOT_FILES = {
    ".gitignore",
    "README.md",
    "README.en.md",
    "AGENTS.md",
    "pytest.ini",
    "install.py",
    "distribution.txt",
    "docs/engineering-workspace-rules.md",
    "docs/language-guides.md",
    "docs/maintenance-and-migration.md",
    "tests/test_install.py",
    "tests/test_distribution.py",
}
PRIVATE = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?:^|[\s\x22'=:(])/(?:home|Users|root|data)/[\w.-]+/"
    r"|\b(?:postgres(?:ql)?|mysql|redis|https?)://[^/\s:@]+:[^/\s@]+@"
    r"|\b(?:password|passwd|secret|api[_-]?key|access[_-]?token|private[_-]?key)"
    r"""["']?\s*[:=]\s*["']?[\w+/.=-]{4,}"""
    r"|\b(?:AKIA[A-Z0-9]{16}|gh[pousr]_[a-zA-Z0-9]{30,})\b"
    r"|\b(?:environment|app_env|deployment_env)\s*[:=]\s*['\"]?prod(?:uction)?\b",
    re.IGNORECASE | re.MULTILINE,
)


def approved(root):
    entries = regular(root / "distribution.txt").decode("utf-8").splitlines()
    ensure(entries == sorted(set(entries)), "distribution.txt 需排序且无重复")
    paths = set(entries)
    ensure(paths >= ROOT_FILES, "缺少根分发文件")
    for name in paths - ROOT_FILES:
        path = Path(name)
        ensure(
            len(path.parts) >= 3
            and path.parts[1] in CATALOG.get(path.parts[0], ())
            and path.as_posix() == name
            and (
                path.parts[2] in {"agents", "assets", "references", "scripts", "tests"}
                or path.parts[2:] == ("SKILL.md",)
            )
            and not {
                "active",
                "archive",
                "reports",
                "storage",
                "models",
                "production",
                "sessions",
                "credentials",
                "examples",
                "private",
            }
            & set(path.parts[2:-1])
            and not any(
                token in path.stem.lower().split(".")
                for token in ("credentials", "private", "secrets", "production")
            )
            and not any(part.startswith(".") for part in path.parts)
            and (
                path.suffix
                in {
                    ".md",
                    ".py",
                    ".yaml",
                    ".toml",
                    ".in",
                    ".json",
                    ".sql",
                    ".go",
                    ".mod",
                    ".mjs",
                    ".rs",
                }
                or path.name in {"VERSION", "editorconfig"}
            ),
            f"不允许的分发路径 {name}",
        )
    ensure(
        all(
            f"{scope}/{name}/SKILL.md" in paths
            for scope, names in CATALOG.items()
            for name in names
        ),
        "Skill 登记与清单不一致",
    )
    return paths


def check_contents(name, raw):
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"非文本内容 {name}") from None
    ensure("\0" not in text, f"二进制内容 {name}")
    ensure(not PRIVATE.search(text), f"疑似私有内容 {name}，请在本地复核")


def check_cache(folder, root):
    """Allow ordinary tool outputs only. Caches are never copied."""
    allowed = {
        "__pycache__": r"[^/]+\.py[co]",
        ".pytest_cache": r"v/cache/(nodeids|lastfailed|stepwise)|README\.md",
        ".ruff_cache": r"[\w.+-]+/[\w-]+",
        ".mypy_cache": r"[\w.+/-]+\.(?:meta\.json|data\.json|db)",
    }
    pending = [folder]
    while pending:
        for item in pending.pop().iterdir():
            name = item.relative_to(root)
            ensure(not item.is_symlink() and not item.is_mount(), f"链接或挂载 {name}")
            if item.is_dir():
                pending.append(item)
                continue
            rel = item.relative_to(folder).as_posix()
            ensure(
                item.is_file()
                and item.stat().st_nlink == 1
                and (
                    rel in {".gitignore", "CACHEDIR.TAG"}
                    or re.fullmatch(allowed[folder.name], rel)
                ),
                f"异常缓存文件 {name}",
            )
            if (
                item.suffix not in {".pyc", ".pyo", ".db"}
                and folder.name != ".ruff_cache"
            ):
                check_contents(name, item.read_bytes())


def check_migrations(kit):
    """Read the generator’s literal pins as data, never run candidate code."""
    tree = ast.parse(regular(kit / "scripts/init_workspace.py"))
    registries = [
        node.value
        for node in tree.body
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "MIGRATIONS" for t in node.targets)
    ]
    ensure(len(registries) == 1 and isinstance(registries[0], ast.Dict), "迁移登记异常")
    pins = ast.literal_eval(registries[0])
    ensure(len(pins) == len(registries[0].keys), "重复的迁移版本")
    folder = kit / "assets/migrations"
    ensure(
        {p.name for p in folder.iterdir()} == {f"{v}.json" for v in pins},
        "迁移资产与登记不一致",
    )
    for version, sha in pins.items():
        ensure(
            isinstance(version, str)
            and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version),
            "无效迁移版本",
        )
        path = folder / f"{version}.json"
        data = regular(path)
        ensure(hashlib.sha256(data).hexdigest() == sha, f"迁移摘要不匹配 {path}")
        ensure(
            json.loads(data)["workspace_version"] == version, f"迁移版本不匹配 {path}"
        )


def check_tree(root, *, scope=None):
    """Walk the disk independently of Git ignores, without following links."""
    directory(root)
    expected = approved(root)
    if scope is not None:
        ensure(scope in CATALOG, "未知安装范围")
        expected = {name for name in expected if name.startswith(scope + "/")}
    parents = {p.as_posix() for name in expected for p in Path(name).parents}
    found = set()

    def visit(folder):
        for item in sorted(folder.iterdir()):
            name = item.relative_to(root).as_posix()
            ensure(not item.is_symlink() and not item.is_mount(), f"链接或挂载 {name}")
            if name == ".git":
                continue
            if item.is_dir() and item.name in CACHE:
                check_cache(item, root)
                continue
            if item.is_dir():
                ensure(name in parents, f"未登记目录 {name}")
                visit(item)
            else:
                ensure(name in expected, f"未登记文件 {name}")
                ensure(item.is_file() and item.stat().st_nlink == 1, f"异常文件 {name}")
                check_contents(name, item.read_bytes())
                found.add(name)

    start = root / scope if scope is not None else root
    directory(start)
    ensure(not start.is_mount(), "拒绝挂载目录")
    visit(start)
    missing = expected - found
    if missing:
        raise ValueError(f"缺少分发文件 {min(missing)}")
    if scope in (None, "skills"):
        check_migrations(root / "skills" / WORKSPACE_SKILL)
    return found


def fingerprint(root, *, source=False):
    directory(root)
    if not root.exists():
        return None
    ensure(not root.is_mount(), f"拒绝挂载点 {root}")
    digest = hashlib.sha256()

    def visit(folder):
        for item in sorted(folder.iterdir()):
            ensure(
                not item.is_symlink() and not item.is_mount(), f"拒绝链接或挂载 {item}"
            )
            if source and item.name in CACHE:
                continue
            if item.is_dir():
                if source:
                    ensure(not item.name.startswith("."), f"源中有隐藏目录 {item}")
                visit(item)
            else:
                digest.update(item.relative_to(root).as_posix().encode() + b"\0")
                digest.update(hashlib.sha256(regular(item)).digest())

    visit(root)
    return digest.hexdigest()


def inspect(source, base, selected):
    dest = base / "skills"
    directory(base)
    directory(dest)
    directory(source)
    check_tree(source.parent, scope=source.name)
    ensure(
        selected and set(selected) <= set(CATALOG[source.name]), "Skill 不属于该范围"
    )
    ensure(
        not (source.is_relative_to(dest) or dest.is_relative_to(source)),
        "源目录与安装目录不能重叠",
    )
    state = base / STATE
    previous = regular(state) if os.path.lexists(state) else None
    managed = json.loads(previous) if previous is not None else {}
    ensure(isinstance(managed, dict), f"无效的安装记录 {state}")
    allowed_state = set(CATALOG[source.name])
    if source.name == "project-skills":
        allowed_state |= set(PROMOTED_PROJECT_SKILLS)
    else:
        allowed_state |= set(RETIRED_USER_SKILLS)
    ensure(set(managed) <= allowed_state, "登记记录与目标范围不符")
    if source.name == "skills":
        expected = {k: v for k, v in managed.items() if k not in RETIRED_USER_SKILLS}
    else:
        expected = managed.copy()
    before, actions = {}, {}
    for name in selected:
        src = source / name
        expected[name] = fingerprint(src, source=True)
        meta = regular(src / "SKILL.md").decode().split("---", 2)
        ensure(
            len(meta) == 3 and f"name: {name}" in meta[1].splitlines(),
            f"Skill 名称异常 {src}",
        )
        actual = before[name] = fingerprint(dest / name)
        if actual is None:
            action = "add"
        elif actual == expected[name]:
            action = "keep"
        elif managed.get(name) == actual:
            action = "update"
        else:
            action = "conflict"
        actions[name] = action
    if source.name == "skills":
        for name in RETIRED_USER_SKILLS:
            actual = fingerprint(dest / name)
            if actual is None:
                continue
            before[name] = actual
            actions[name] = "remove" if managed.get(name) == actual else "conflict"
    if source.name == "project-skills":
        return previous, before, expected, actions, None
    versions = [
        regular(source / name / "assets/VERSION").decode().strip()
        for name in VERSIONED_SKILLS
    ]
    version = versions[0]
    ensure(
        re.fullmatch(r"\d+\.\d+\.\d+", version) and len(set(versions)) == 1,
        "engineering-workspace 与 python-project-engineering 版本不匹配，"
        "请核对 assets/VERSION",
    )
    for f in ("tools/check.py", "tools/session.py", "tools/workspace.py", "README.md"):
        regular(source / WORKSPACE_SKILL / "assets/workspace/plan" / f)
    return previous, before, expected, actions, version


def installed_version(base, source_version):
    kit = base / "skills" / WORKSPACE_SKILL
    if not kit.exists():
        legacy = base / "skills/python-project-scaffold"
        kit = legacy if legacy.exists() else kit
    if not kit.exists():
        return None, "absent"
    path = kit / "assets/VERSION"
    if path.resolve() == path and path.is_file():
        value = regular(path).strip()
        if re.fullmatch(rb"[0-9]{1,9}\.[0-9]{1,9}\.[0-9]{1,9}", value):
            current = value.decode("ascii")
            if current == source_version:
                return current, "same"
            if tuple(map(int, current.split("."))) > tuple(
                map(int, source_version.split("."))
            ):
                return current, "downgrade"
            return current, "upgrade"
    return None, "unknown"


def install(source, base, dry_run, selected=SKILLS):
    previous, before, expected, actions, version = inspect(source, base, selected)
    dest = base / "skills"
    installed, direction = (
        installed_version(base, version) if version else (None, "not-applicable")
    )
    print(
        json.dumps(
            dict(
                scope="user" if version else "project",
                target=str(dest),
                version=version,
                installed_version=installed,
                version_change=direction,
                dry_run=dry_run,
                skills=actions,
                record="keep"
                if previous and json.loads(previous) == expected
                else "write",
            ),
            ensure_ascii=False,
            indent=2,
        )
    )
    if direction in {"downgrade", "unknown"}:
        print("警告：已安装的模板版本较高或未知，请核对变更和备份。", file=sys.stderr)
    if source.name == "project-skills" and dest.is_dir():
        present = {p.name for p in dest.iterdir() if p.is_dir()}
        shadowed = sorted(present & set(SKILLS))
        if shadowed:
            names = ", ".join(shadowed)
            print(
                f"警告：项目 .agents/skills 含与用户级同名目录（遮蔽风险）：{names}",
                file=sys.stderr,
            )
        retired = sorted(present & {"postgresql-db-creator"})
        if retired:
            print(
                f"警告：项目 .agents/skills 含已退役目录：{', '.join(retired)}",
                file=sys.stderr,
            )
    ensure(
        "conflict" not in actions.values(),
        "同名目录含本地修改或未知内容，未写入。请先比对并备份。",
    )
    if dry_run or (
        previous
        and json.loads(previous) == expected
        and set(actions.values()) == {"keep"}
    ):
        return
    base.mkdir(mode=0o700, exist_ok=True)
    dest.mkdir(mode=0o700, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".agent-rules-", dir=base))
    fresh, old = stage / "new", stage / "previous"
    old.mkdir()
    if previous is not None:
        (old / STATE).write_bytes(previous)
    record = stage / STATE
    record.write_text(json.dumps(expected, indent=2, sort_keys=True) + "\n")
    changes = [n for n, a in actions.items() if a != "keep"]
    swapped = []
    try:
        for name in changes:
            if actions[name] == "remove":
                continue
            shutil.copytree(
                source / name,
                fresh / name,
                symlinks=True,
                ignore=shutil.ignore_patterns(*CACHE),
            )
            ensure(fingerprint(fresh / name) == expected[name], f"复制不一致 {name}")
        ensure(
            inspect(source, base, selected)
            == (previous, before, expected, actions, version),
            "预检后源或目标已改变",
        )
        for name in changes:
            target = dest / name
            ensure(fingerprint(target) == before[name], f"安装前目标改变 {name}")
            if before[name] is not None:
                target.rename(old / name)
            swapped.append(name)
            if actions[name] != "remove":
                (fresh / name).rename(target)
        for name in selected:
            ensure(fingerprint(dest / name) == expected[name], f"安装校验失败 {name}")
        for name, action in actions.items():
            if action == "remove":
                ensure(not os.path.lexists(dest / name), f"清理校验失败 {name}")
        record.replace(base / STATE)
    except BaseException:
        print(f"切换异常，保留现场 {stage}", file=sys.stderr)
        if record.exists():
            for name in reversed(swapped):
                target = dest / name
                if (
                    actions[name] != "remove"
                    and not (fresh / name).exists()
                    and fingerprint(target) == expected[name]
                ):
                    target.rename(fresh / name)
                if (old / name).exists() and not os.path.lexists(target):
                    (old / name).rename(target)
        raise
    if any(a in {"update", "remove"} for a in actions.values()):
        print(f"原件与上次安装记录保留在 {old}", file=sys.stderr)
    else:
        shutil.rmtree(stage)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--dry-run", action="store_true", help="仅检查，不写入")
    parser.add_argument(
        "--project", type=Path, help="已有项目根目录，只写该项目的 .agents"
    )
    parser.add_argument(
        "--skill",
        action="append",
        help="项目级 Skill，可重复指定",
    )
    args = parser.parse_args(argv)
    if (args.project is None) != (args.skill is None):
        parser.error("--project 和 --skill 必须同时使用")
    if args.skill is not None:
        for name in args.skill:
            if name in PROMOTED_PROJECT_SKILLS:
                raise ValueError(
                    f"{name} 已升格为用户级 Skill，"
                    f"请改用默认安装并清理项目 .agents/skills/{name} 以避免遮蔽"
                )
            if name not in PROJECT_SKILLS:
                parser.error(
                    f"无效的 --skill 选项: {name}（可选: {', '.join(PROJECT_SKILLS)}）"
                )
    home = Path.home()
    directory(home)
    root, source, selected = home, SOURCE, SKILLS
    if args.project is not None:
        root = args.project.expanduser().absolute()
        directory(root)
        ensure(
            root != home
            and not root.is_relative_to(home / ".agents")
            and not root.is_relative_to(SOURCE.parent)
            and root != Path(root.anchor),
            "目标必须是独立项目，禁止写入用户目录或规则仓库",
        )
        ensure(
            any(
                (root / name).exists()
                for name in (
                    ".git",
                    "README.md",
                    "AGENTS.md",
                    "pyproject.toml",
                    "package.json",
                    "go.mod",
                    "Cargo.toml",
                    "Makefile",
                )
            ),
            "请选择有 Git、README、AGENTS 或项目配置的现有项目根目录",
        )
        source = SOURCE.parent / "project-skills"
        selected = tuple(dict.fromkeys(args.skill))
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        install(source, root / ".agents", args.dry_run, selected)
    finally:
        os.close(fd)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130) from None
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
