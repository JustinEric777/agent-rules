"""Review, plan, and migrate one existing public CLI in isolation."""

import json
import shutil
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "python-project-scaffold/tests")
)
from check import KIT, PY, WORK, run, save, snapshot, tool  # noqa: E402


def audit_target(project, *args, fail=False):
    return run(
        PY,
        "-I",
        "-B",
        Path(__file__).resolve().parents[1] / "scripts/audit.py",
        "--target",
        project,
        *args,
        fail=fail,
    )


project = WORK / "orders"
project.mkdir()
entry = project / "register.py"
main = """import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        print("invalid order", file=sys.stderr)
        return 2
    record = sys.argv[1].strip()
    Path("order.txt").write_text(record, encoding="utf-8")
    print(record)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
"""
entry.write_text(main)
(project / "README.md").write_text("python register.py ORDER")
legacy = """from pathlib import Path
from urllib.parse import parse_qs


def application(environ, start_response):
    key = parse_qs(environ["QUERY_STRING"]).get("order", [""])[0].strip()
    if not key:
        start_response("400 Bad Request", [])
        return [b"invalid order"]
    Path("order.txt").write_text(key, encoding="utf-8")
    start_response("200 OK", [])
    return [key.encode()]
"""
(project / "api").mkdir()
(project / "api/router.py").write_text(legacy)
launcher = project / "serve.sh"
launcher.write_text("exec gunicorn api.router:application\n")
original = snapshot(project)
tool("init_workspace", project)
before = snapshot(project)
assert all(before[k] == v for k, v in original.items())
audit = json.loads(audit_target(project))
assert before == snapshot(project) and "register.py" in audit["entries"][0]
assert audit["possible_writes"] and audit["style"]["review"] and not audit["configured"]
assert audit["review"]["must_fix"] and audit["review"]["recommend"]
assert audit["categories"]["unconfigured"]
assert audit["review"]["must_fix"] == audit["categories"]["error"]
assert audit["review"]["preserve_pending_review"]["entries"] == audit["entries"]
assert audit["review"]["unverified"]["possible_writes"]
assert audit["entry_write_overlap"]["write_text"] == ["api/router.py", "register.py"]
assert any(
    x["value"] == "gunicorn api.router:application" for x in audit["entrypoints"]
)
plan = project / "plan"
(plan / "active").mkdir(parents=True)
task = plan / "active/project-alignment.md"
task.write_text("""# 订单登记
## 当前续接检查点
保留 WSGI api.router:application 与 serve.sh，复用登记用例。保留 register.py 入口与退出码。register.main 校验移至领域，用例调度，写入归 store。调用方是原脚本用户。数据覆盖风险由隔离前后回读控制。基线后迁移，输出、错误或原件保留不一致则停止并恢复本步。
""")
(plan / "README.md").write_text("[登记](active/project-alignment.md)")
assert {k for k, v in snapshot(project).items() if before.get(k) != v} == {
    "plan/README.md",
    "plan/active/project-alignment.md",
}


def contract():
    assert run(PY, entry, " abc ", cwd=WORK) == "abc\n"
    assert (WORK / "order.txt").read_text() == "abc"
    import subprocess

    failed = subprocess.run([PY, entry, " "], capture_output=True, text=True, cwd=WORK)
    assert (
        failed.returncode == 2
        and failed.stderr == "invalid order\n"
        and not failed.stdout
    )
    assert (WORK / "order.txt").read_text() == "abc"

    run(
        PY,
        "-B",
        "-c",
        """import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from api.router import application
for query, code, expected in [('order=+http+', '200', b'http'),('order=+', '400', b'invalid order')]:
    statuses = []
    assert application({'QUERY_STRING':query}, lambda s,h: statuses.append(s)) == [expected]
    assert len(statuses) == 1 and statuses[0].startswith(code)
    assert Path('order.txt').read_text() == 'http'
""",
        str(project),
        cwd=WORK,
    )
    assert snapshot(project)["serve.sh"] == original["serve.sh"]


contract()
entry.write_text(main.replace("return 2", "return 3"))
try:
    contract()
except AssertionError:
    entry.write_text(main)
else:
    raise AssertionError("missed breaking change")
assert snapshot(project)["register.py"] == before["register.py"]
files = {
    "register.py": """from cli.command import main

if __name__ == "__main__":
    raise SystemExit(main())
""",
    "api/router.py": """from urllib.parse import parse_qs

from bootstrap.orders import execute


def application(environ, start_response):
    try:
        record = execute(parse_qs(environ["QUERY_STRING"]).get("order", [""])[0])
    except ValueError as error:
        start_response("400 Bad Request", [])
        return [str(error).encode()]
    start_response("200 OK", [])
    return [record.encode()]
""",
    "cli/command.py": """import sys

from bootstrap.orders import execute


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    try:
        print(execute(args[0] if len(args) == 1 else ""))
    except ValueError as error:
        print(error, file=sys.stderr)
        return 2
    return 0
""",
    "bootstrap/orders.py": """from store.orders import save
from workflow.orders import register


def execute(order: str) -> str:
    return register(order, save)
""",
    "workflow/orders.py": """from collections.abc import Callable

from domain.order import validate


def register(order: str, save: Callable[[str], None]) -> str:
    record = validate(order)
    save(record)
    return record
""",
    "domain/order.py": """def validate(order: str) -> str:
    if not order.strip():
        raise ValueError("invalid order")
    return order.strip()
""",
    "store/orders.py": """from pathlib import Path


def save(record: str) -> None:
    Path("order.txt").write_text(record, encoding="utf-8")
""",
    ".editorconfig": (KIT / "assets/project/editorconfig").read_text(),
    "pyproject.toml": (KIT / "assets/project/style.toml").read_text()
    + """
[project]
name="legacy-order"
version="0.1"
requires-python=">=3.12"
[dependency-groups]
dev=["ruff==0.14.10"]
[tool.engineering]
public=["domain.order"]
[tool.engineering.modules]
register="entry"
api="api"
cli="cli"
bootstrap="bootstrap"
workflow="workflow"
domain="domain:orders"
store="store"
[tool.engineering.allowed]
register = ["cli"]
api = ["bootstrap"]
cli = ["bootstrap"]
bootstrap = ["workflow","store"]
workflow = ["domain"]
domain = []
store = []
""",
}
for name, data in files.items():
    path = project / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(data)
contract()
report = json.loads(audit_target(project, "--check"))
assert sorted(report["callers"]["bootstrap.orders"]) == ["api.router", "cli.command"]
assert not report["entry_write_overlap"]
assert not report["style"]["review"]
assert not report["review"]["must_fix"] and not report["review"]["recommend"]
settings = run(
    "ruff", "check", "--no-cache", "--show-settings", "cli/command.py", cwd=project
)
assert "88" in settings and (
    "3.12" in settings or "Py312" in settings or "py312" in settings
), settings[:500]
assert report["callers"]["store.orders"] == ["bootstrap.orders"]
assert not any("workflow/" in e for e in report["possible_writes"] if "write_text" in e)
run("ruff", "check", "--no-cache", "--select", "E4,E7,E9,F,I", ".", cwd=project)
run("ruff", "format", "--no-cache", "--check", ".", cwd=project)
# Additional review cases live outside the original contract fixture.
probe = WORK / "review"
shutil.copytree(project, probe)
source = probe / "workflow/review.py"
source.write_text("""from collections.abc import Callable

def check(key, load: Callable, save: Callable):
    return load(key)

def confirm(key, load: Callable, save: Callable):
    save(load(key))

class Proxy:
    def save(self, record):
        return self.port.save(record)

def normalize(text):
    return text.strip()

class Guard:
    def write(self, value):
        with self.transaction():
            return self.port.save(value)
""")
test = probe / "tests/test_architecture.py"
test.parent.mkdir(exist_ok=True)
test.write_text("raise RuntimeError('do not import')")
before_review = snapshot(probe)
result = json.loads(audit_target(probe, "--check"))
notes = result["review"]["recommend"]
assert not result["review"]["must_fix"] and len(notes) == 2, notes
assert (
    "confirm" in notes[0]
    and "Proxy.save" in notes[1]
    and all("workflow/review.py:" in note for note in notes)
)
assert result["architecture_tests"]["candidates"] == ["tests/test_architecture.py"]
assert snapshot(probe) == before_review
source.write_text(source.read_text() + "\nfrom store.orders import save\n")
before_review = snapshot(probe)
failure = json.loads(audit_target(probe, "--check", fail=True))
assert any("forbidden dependency" in msg for msg in failure["review"]["must_fix"])
assert failure["review"]["recommend"] == notes and snapshot(probe) == before_review
routing = WORK / "routing"
routing.mkdir()
(routing / "pyproject.toml").write_text('[project.scripts]\nlegacy = "manage:main"\n')
(routing / "manage.py").write_text("""import argparse
from fastapi import FastAPI

raise RuntimeError("never import")
app = FastAPI()
parser = argparse.ArgumentParser()
parser.add_argument("--host")
commands = parser.add_subparsers()
commands.add_parser("status")
commands.add_parser("register")

@app.post("/order")
def register():
    pass

def main():
    pass
""")
(routing / "scripts").mkdir()
(routing / "scripts/run.sh").write_text(
    "uvicorn manage:app --port 8000\ntouch side-effect\n"
)
(routing / "escape.sh").symlink_to(launcher)
baseline = snapshot(routing)
inventory = json.loads(audit_target(routing))
assert snapshot(routing) == baseline and not (WORK / "side-effect").exists()
records = inventory["entrypoints"]
assert all(":" in record["location"] for record in records)
assert {
    ("parameter", "--host"),
    ("management?", "status"),
    ("command", "register"),
    ("route?", "app.post /order"),
    ("export", "app"),
    ("launcher?", "uvicorn manage:app"),
} <= {(x["kind"], x["value"]) for x in records}
assert not any("escape.sh" in record["location"] for record in records)
assert inventory["scripts"] == {"legacy": "manage:main"}
save(
    inventory=[
        "CLI parameters, management and business subcommands",
        "ASGI, WSGI, shell and project.scripts",
        "no imports, no writes",
        "duplicate write candidates before extraction",
    ],
    design=[
        "callback group",
        "pass-through",
        "pure function and transaction retained",
        "custom gate detected without import",
        "hard violation exits nonzero",
    ],
    mode="isolated orders fixture",
    audit_groups=sorted(audit["review"]),
    ruff_settings="cli/command.py",
    audit_unchanged=before,
    plan_writes=["plan/README.md", "plan/active/project-alignment.md"],
    apply=[
        "api/router.py",
        "register.py",
        "cli",
        "bootstrap",
        "workflow",
        "domain",
        "store",
    ],
    baseline_and_final=[
        "WSGI 200/400, script preserved, shared bootstrap",
        "exit 0",
        "exit 2",
        "stdout/stderr",
        "readback",
        "preserve on error",
    ],
    fault="exit 3 caught and reverted",
)
