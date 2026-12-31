"""Exercise the user skills in an independent user directory, offline."""

import re
import shutil

from check import KIT, PY, WORK, run, save, snapshot
from discovery import discover

home = WORK / "portable home"
user = home / ".agents/skills"
user.mkdir(parents=True)
empty = home / "empty"
empty.mkdir()
run("git", "init", "-q", cwd=empty)


def check_links(file):
    for target in re.findall(
        r"\]\(([^)\s]+)\)", re.sub(r"`[^`]*`", "", file.read_text())
    ):
        if "://" not in target:
            assert (file.parent / target.split("#")[0]).exists(), (file, target)


def install(source):
    dest = user / source.name
    shutil.copytree(source, dest)
    assert snapshot(source) == snapshot(dest)
    for file in dest.rglob("*.md"):
        if file != dest / "assets/project/agents.md":
            check_links(file)
    return dest


ew = install(KIT.parent / "engineering-workspace")
kit = install(KIT)
project = home / "sample"


def initialize(path, *args, fail=False):
    return run(
        PY,
        "-B",
        kit / "scripts/init_project.py",
        "--target",
        path,
        "--python",
        "3.12",
        "--name",
        "sample",
        *args,
        fail=fail,
    )


initialize(project)
# Links in the rendered map resolve relative to the project root.
check_links(project / "AGENTS.md")
run(PY, "-B", ew / "scripts/init_workspace.py", "--target", project)
audit = kit / "scripts/audit.py"


def inspect(fail=False):
    return run(PY, "-I", "-B", audit, "--target", project, "--check", fail=fail)


inspect()
version = ew / "assets/VERSION"
old = version.read_bytes()
version.write_text("0.0.0")
assert "engineering-workspace" in inspect(True)
version.write_bytes(old)
detached = home / "detached"
ew.rename(detached)
assert "engineering-workspace" in inspect(True)
assert run(PY, "-B", "-m", "cli.cli", " demo ", cwd=project) == "demo\n"
run(
    PY,
    "-I",
    "-B",
    "plan/tools/inspect_project.py",
    "--target",
    ".",
    "--check",
    cwd=project,
)
run(PY, "-I", "-B", "plan/tools/check.py", cwd=project)
run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=project)
run(PY, "-I", "-B", "plan/tools/workspace.py", "check", "--kit", ew, cwd=project)


def default_nodes():
    return run(
        PY,
        "-B",
        "-m",
        "pytest",
        "--collect-only",
        "-q",
        "-p",
        "no:cacheprovider",
        cwd=project,
    ).splitlines()[:-1]


nodes = default_nodes()
assert any("tests/test_cli.py" in n for n in nodes) and not any(
    "plan/" in n for n in nodes
)
(project / "plan").rename(home / "unplugged")
assert nodes == default_nodes()
run(PY, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", cwd=project)
assert run(PY, "-B", "-m", "cli.cli", " demo ", cwd=project) == "demo\n"
detached.rename(ew)
pg_project = home / "pg case"
initialize(pg_project, "--features", "cli,workflow,postgresql")
assert (
    snapshot(pg_project / "db").items()
    >= snapshot(kit / "assets/db/postgresql").items()
)
for name in (
    "karpathy-guidelines",
    "project-doc-creator",
    "go-project-engineering",
    "rust-project-engineering",
):
    source = KIT.parent / name
    if source.is_dir():
        install(source)
try:
    install(KIT)
except FileExistsError:
    pass
else:
    raise AssertionError("duplicate install")
db_tests = run(
    PY,
    "-m",
    "pytest",
    "-q",
    "-p",
    "no:cacheprovider",
    kit / "tests/test_validate_db_module.py",
    cwd=empty,
)
assert "3 passed" in db_tests, db_tests
if shutil.which("codex"):
    actual = discover(home, empty)
    assert sorted(actual) == sorted(
        (d.name, "user", str(d / "SKILL.md")) for d in user.iterdir()
    ), actual
else:
    actual = "not run, codex unavailable"
save(
    discovery=actual,
    validator_tests=3,
    relocation=True,
    without_plan_and_skill=True,
    detached_cli_session_and_gate=True,
    negatives=[
        "missing workspace peer",
        "wrong version",
        "duplicate directory",
    ],
)
