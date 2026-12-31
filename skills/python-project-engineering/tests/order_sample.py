"""Render three iterations in an owned, isolated project. Keep the public CLI stable."""

import json
import shutil

from check import KIT, PY, WORK, digest, run, save, snapshot, tool

target = WORK / "orders"
assets = KIT / "tests/fixtures/orders"
tool(
    "init_project",
    target,
    "--name",
    "orders",
    "--python",
    "3.12",
    "--features",
    "cli,workflow,sqlite",
)
tool("init_workspace", target)
(target / "workflow/labels.py").unlink()
cfg = target / "pyproject.toml"
prefix = cfg.read_text().split("[tool.engineering]")[0]
gate = target / "tests/architecture/inspect_project.py"


def check(fail=False):
    return json.loads(
        run(PY, "-I", "-B", gate, "--target", ".", "--check", cwd=target, fail=fail)
    )


def stage(name):
    shutil.copytree(assets / name, target, dirs_exist_ok=True)
    assert (target / "bootstrap.py").is_file()
    assert not (target / "bootstrap").exists()
    assert (target / "cli/cli.py").is_file()
    extra = name != "base"
    roles = dict(
        cli="cli",
        api="api",
        workflow="workflow",
        orders="domain:orders",
        bootstrap="bootstrap",
        db="db",
    )
    allowed = dict(
        cli=["bootstrap"],
        api=["bootstrap"],
        workflow=["orders"],
        bootstrap=["workflow", "db"],
        db=["orders"],
        orders=[],
    )
    public = ["orders.public"]
    if extra:
        roles["fulfillment"] = "domain:fulfillment"
        allowed["fulfillment"] = ["orders"]
        allowed["workflow"].append("fulfillment")
        public.append("fulfillment.public")
    if name == "lifecycle":
        public.append("orders.lifecycle")
    cfg.write_text(
        prefix
        + "[tool.engineering]\npublic = "
        + json.dumps(public)
        + "\n"
        + "".join(
            "[tool.engineering."
            + key
            + "]\n"
            + "".join(f"{k} = {json.dumps(v)}\n" for k, v in mapping.items())
            for key, mapping in [("modules", roles), ("allowed", allowed)]
        )
    )
    result = run(PY, "-m", "unittest", "discover", "-s", "tests", "-v", cwd=target)
    assert (
        "test_entry_layout" in result
        and "test_dependency_boundaries" in result
        and "test_http" in result
    )
    if name == "lifecycle":
        assert "test_atomic_dispatch" in result and "test_dispatch" in result


stage("base")
cli = [PY, "-m", "cli.cli", "iteration.sqlite", "abc"]
assert run(*cli, "original", cwd=target) == "original\n"
other = [*cli[:-1], "xyz"]
assert run(*other, "old", cwd=target) == "old\n"
stage("extension")
run(
    PY,
    "-c",
    "from bootstrap import dispatch;from pathlib import Path;dispatch(Path('iteration.sqlite'),'abc')",
    cwd=target,
)
assert run(*cli, cwd=target) == "original\n"
stage("lifecycle")
assert "already shipped" in run(*cli, "--cancel", fail=True, cwd=target)
assert run(*cli, "--status", cwd=target) == "shipped\n"
assert run(*other, "--cancel", cwd=target) == "cancelled\n"
assert "already cancelled" in run(*other, "--cancel", fail=True, cwd=target)
assert "unknown order" in run(*other[:-1], "missing", "--cancel", fail=True, cwd=target)
assert run(*other, "--status", cwd=target) == "cancelled\n"
assert run(*cli, cwd=target) == "original\n"
run(
    PY,
    "-c",
    """from pathlib import Path
from db.connection import open_connection
with open_connection(Path('iteration.sqlite')) as db:
    assert db.execute("SELECT * FROM items ORDER BY item_id").fetchall()==[('abc','original'),('xyz','old')]
    assert db.execute("SELECT * FROM shipments").fetchall()==[('abc',)]
    assert db.execute("SELECT * FROM order_states ORDER BY order_id").fetchall()==[('abc','shipped'),('xyz','cancelled')]
""",
    cwd=target,
)
bad = target / "fulfillment/foreign.py"
bad.write_text("from db.orders import Orders\n")
assert any("forbidden dependency" in e for e in check(True)["errors"])
bad.unlink()
run("ruff", "check", "--no-cache", ".", cwd=target)
run("ruff", "format", "--no-cache", "--check", ".", cwd=target)
save(
    project="isolated orders",
    real_project=False,
    assets=digest(json.dumps(snapshot(assets)).encode()),
    iterations=["base", "extension", "lifecycle"],
    entries=["bootstrap.py", "cli/cli.py"],
    verified=[
        "legacy shipped backfill / cancellation rejected",
        "old pending cancelled / duplicate rejected / unknown rejected",
        "dispatch after cancellation rejected",
        "rollback after status and shipment writes",
        "readback of three tables in fresh process",
        "CLI insert / duplicate exit 2 / new process",
        "WSGI 200/400",
        "rollback after insert",
        "dispatch existing order across iterations",
        "reject missing or shipped",
        "reject foreign write path",
        "read back both tables",
        "gate",
        "Ruff",
    ],
)
