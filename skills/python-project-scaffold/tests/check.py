"""Standalone isolated scaffold and recovery fixtures."""

import contextlib
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

KIT = Path(__file__).resolve().parents[1]
tmp = tempfile.TemporaryDirectory(prefix="engineering-")
WORK = Path(tmp.name)
PY = sys.executable


def digest(data):
    return hashlib.sha256(data).hexdigest()


def snapshot(root):
    return {
        str(p.relative_to(root)): digest(p.read_bytes())
        for p in sorted(root.rglob("*"))
        if p.is_file() and not p.is_symlink()
    }


def run(*cmd, cwd=WORK, fail=False, **kw):
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, **kw)
    if (result.returncode != 0) != fail:
        raise AssertionError(
            (cmd, result.returncode, result.stdout[-1400:], result.stderr[-1400:])
        )
    return result.stdout + result.stderr


def tool(action, target, *args, **kw):
    return run(
        PY, "-B", KIT / "scripts" / f"{action}.py", "--target", target, *args, **kw
    )


def save(**kwargs):
    data = dict(
        version=(KIT / "assets/VERSION").read_text().strip(),
        python=sys.version.split()[0],
        **kwargs,
    )
    if path := os.getenv("ENGINEERING_RESULT"):
        Path(path).write_text(json.dumps(data))
    print(data)


def server_checks(cwd, prefix):
    module = prefix + "api.server"
    cmd = [PY, "-B", "-m", module]
    assert run(PY, "-B", "-c", f"import {module}", cwd=cwd, timeout=5) == ""
    assert "--port" in run(*cmd, "--help", cwd=cwd, timeout=5)
    for args in (["--port", "0"], ["--port", "65536"], ["--po", "1"]):
        res = subprocess.run(
            [*cmd, *args], cwd=cwd, text=True, capture_output=True, timeout=5
        )
        assert res.returncode == 2 and not res.stdout and "usage:" in res.stderr
    if prefix:
        return
    import socket
    import time
    from http.client import HTTPConnection

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        host, port = probe.getsockname()
    process = subprocess.Popen(
        [*cmd, "--port", str(port)],
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        deadline = time.monotonic() + 12
        while process.poll() is None and time.monotonic() < deadline:
            conn = HTTPConnection(host, port, timeout=2)
            try:
                conn.connect()
                conn.request(
                    "POST",
                    "/label",
                    '{"label":" ready "}',
                    {"Content-Type": "application/json"},
                )
                response = conn.getresponse()
                assert response.status == 200 and json.loads(response.read()) == {
                    "label": "ready"
                }
                break
            except ConnectionRefusedError:
                time.sleep(0.05)
            finally:
                conn.close()
        else:
            raise AssertionError("server did not become ready")
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            _, logs = process.communicate(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise
    assert process.returncode in (0, -15) and "Application shutdown complete" in logs, (
        logs
    )
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        probe.bind((host, port))


def scaffold():
    def init(root, layout, features, *args, **kw):
        return tool(
            "init_project",
            root,
            "--name",
            "sample",
            "--python",
            "3.12",
            "--features",
            features,
            "--layout",
            layout,
            *args,
            **kw,
        )

    invalid = WORK / "invalid"
    for selection in (
        "cli",
        "workflow",
        "server,workflow",
        "workflow,cli,server",
        "workflow,api,server",
        "workflow,api,fastapi",
        "workflow,other",
        "workflow,cli,sqlite,postgresql",
    ):
        assert "features" in init(invalid, "root", selection, fail=True)
        assert not invalid.exists()
    for feature in ("api", "fastapi"):
        pure = WORK / feature
        init(pure, "root", "workflow," + feature)
        config = (pure / "pyproject.toml").read_text()
        assert "cli" not in config and "uvicorn" not in config
        assert not (pure / "cli").exists() and not (pure / "tests/test_cli.py").exists()
        assert not (pure / "api/server.py").exists()
        for f in ("README.md", "AGENTS.md", "docs/api.md"):
            assert "cli.cli" not in (pure / f).read_text()
        if feature == "api":
            assert "fastapi" not in config and "httpx" not in config
        else:
            assert "fastapi" in config and "httpx" in config
        result = run(
            PY, "-B", "-m", "unittest", "discover", "-s", "tests", "-v", cwd=pure
        )
        assert "test_contract" in result and "test_dependency_boundaries" in result
    packaged = WORK / "packaged"
    init(packaged, "src", "workflow,fastapi,server,postgresql")
    config = (packaged / "pyproject.toml").read_text()
    assert "psycopg" in config and "uvicorn" in config
    assert (packaged / "src/sample/db/schema.sql").is_file()
    server_checks(packaged / "src", "sample.")
    a = WORK / "root"
    b = WORK / "installed"
    for root, layout, features in [
        (a, "root", "cli,workflow"),
        (b, "src", "cli,workflow,api,sqlite"),
    ]:
        init(root, layout, features, "--dry-run")
        assert not root.exists()
        init(root, layout, features)
        source = root / "src/sample" if layout == "src" else root
        assert {p.name for p in (source / "cli").iterdir()} == {"__init__.py", "cli.py"}
        assert not (source / "bootstrap.py").exists()
        old = snapshot(root)
        init(root, layout, features)
        assert old == snapshot(root)
        tool("init_workspace", root)
        product_gate = root / "tests/architecture/inspect_project.py"
        assert (
            product_gate.read_bytes()
            == (KIT / "scripts/inspect_project.py").read_bytes()
            == (root / "plan/tools/inspect_project.py").read_bytes()
        )
        assert (root / "docs/code-design.md").read_bytes() == (
            KIT / "references/code-design.md"
        ).read_bytes()
        assert not (root / "orders").exists()
        rules = (root / "AGENTS.md").read_text()
        if layout == "src":
            assert all(
                f"src/sample/{role}/" in rules
                for role in ("cli", "workflow", "api", "db")
            )
        else:
            assert "`cli/`" in rules and "`api/`" not in rules and "`db/`" not in rules
        for doc in [root / "AGENTS.md", *(root / "docs").glob("*.md")]:
            import re

            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                assert (doc.parent / link).is_file(), (doc, link)
        shutil.move(root / "plan", WORK / (layout + "-local-plan"))
        run("ruff", "format", "--check", "--no-cache", ".", cwd=root)
        run("ruff", "check", "--no-cache", ".", cwd=root)
    isolated = dict(
        os.environ,
        HOME=str(WORK / "uninstalled"),
        PYTHONPATH="",
        PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
    )

    def discovery(root, interpreter, framework, base):
        args = (
            ["pytest", "-v", "-p", "no:cacheprovider"]
            if framework == "pytest"
            else ["unittest", "discover", "-s", "tests", "-v"]
        )

        def execute(fail=False):
            result = run(
                interpreter, "-B", "-m", *args, cwd=root, env=isolated, fail=fail
            )
            assert (
                "test_entry_layout" in result
                and "test_dependency_boundaries" in result
                and "test_cli" in result
            ), result
            if not fail:
                assert (
                    sum(
                        "test_dependency_boundaries" in line
                        for line in result.splitlines()
                    )
                    == 1
                ), result
            return result

        execute()
        bad = base / "workflow/leak.py"
        bad.write_text(
            "def unused():\n    import "
            + ("sample." if base != root else "")
            + "cli.cli\n"
        )
        duplicate = base / "cli/command.py"
        folder = base / "bootstrap"
        if base == root:
            duplicate.touch()
            expected = "duplicate CLI entry"
            state = snapshot(root)
            assert "audit first" in init(root, "root", "cli,workflow", fail=True)
            assert snapshot(root) == state
        else:
            folder.mkdir()
            expected = "use one bootstrap.py"
        failure = execute(True)
        assert "test_entry_layout" in failure and expected in failure, failure
        if base == root:
            duplicate.unlink()
        else:
            folder.rmdir()
        assert "forbidden dependency" in failure and "workflow/leak.py" in failure, (
            failure
        )
        bad.unlink()
        execute()

    discovery(a, PY, "pytest", a)
    env = dict(
        os.environ,
        UV_CACHE_DIR=str(WORK / "uv-cache"),
        UV_OFFLINE="1",
        UV_PYTHON=sys.executable,
        UV_LINK_MODE="copy",
    )
    run("uv", "venv", "--offline", env=env, cwd=b)
    run(
        PY,
        "-c",
        "from setuptools.build_meta import build_wheel; build_wheel('dist')",
        cwd=b,
    )
    run(
        "uv",
        "pip",
        "install",
        "--offline",
        "--python",
        b / ".venv/bin/python",
        "--no-deps",
        next((b / "dist").glob("*.whl")),
        env=env,
        cwd=b,
    )
    py = b / ".venv/bin/python"
    discovery(b, py, "unittest", b / "src/sample")
    assert run(py, "-B", "-m", "sample.cli.cli", " abc ", env=isolated) == "abc\n"
    run(
        py,
        "-c",
        """from sample.api.router import application
from wsgiref.util import setup_testing_defaults
from sample.db.connection import open_connection
from sample.db.repository import ItemRepository, Item
from sample.db.schema import initialize_schema
from pathlib import Path
for query,status,body in [("label=+abc+","200",b"abc"),("","400",b"empty label")]:
    env={}
    setup_testing_defaults(env)
    env.update(PATH_INFO="/label",QUERY_STRING=query)
    seen=[]
    assert application(env,lambda s,h:seen.append(s))==[body] and seen[0].startswith(status)
path=Path("sample.sqlite")
with open_connection(path) as db:
    initialize_schema(db)
    ItemRepository(db).add(Item("1","O'Neil"))
try:
    with open_connection(path) as db:
        ItemRepository(db).add(Item("2","rollback"))
        raise RuntimeError()
except RuntimeError:pass
with open_connection(path) as db:
    repo=ItemRepository(db)
    assert repo.get("1").label=="O'Neil" and repo.get("2") is None
""",
    )
    c = WORK / "service"
    init(c, "root", "cli,workflow,fastapi,server")
    server_checks(c, "")
    run(PY, "-B", "-m", "unittest", "discover", "-s", "tests", cwd=c, env=isolated)
    run("ruff", "check", "--no-cache", ".", cwd=c)
    run("ruff", "format", "--check", "--no-cache", ".", cwd=c)
    run(
        PY,
        "-c",
        """import asyncio
import httpx
import io
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch, call
from api.app import app
from cli.cli import main
from workflow import labels
async def contract():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url="http://fixture") as client:
        with patch.object(labels, "normalize", wraps=labels.normalize) as use_case:
            for text,status in [(' demo ',200),('',422),(' ',400)]:
                result=await client.post('/label',json={'label':text})
                assert result.status_code==status and (status!=200 or result.json()=={'label':'demo'})
                if status==422:
                    use_case.assert_not_called()
                    continue
                out,err=io.StringIO(),io.StringIO()
                with redirect_stdout(out),redirect_stderr(err):
                    try:
                        code=main([text])
                    except SystemExit as exc:
                        code=exc.code
                assert use_case.call_args_list==[call(text),call(text)]
                use_case.reset_mock()
                if status==200:
                    assert code==0 and out.getvalue()==result.json()["label"]+"\\n" and not err.getvalue()
                else:
                    assert code==2 and not out.getvalue() and result.json()["detail"] in err.getvalue()
        with patch.object(labels, "normalize", side_effect=RuntimeError("private failure")), redirect_stderr(io.StringIO()) as err:
            assert main(["demo"])==1 and "private failure" not in err.getvalue()
        with patch.object(labels, "normalize", side_effect=KeyboardInterrupt):
            assert main(["demo"])==130
asyncio.run(contract())""",
        cwd=c,
        timeout=15,
    )
    for name in ("storage", "resources", "models"):
        (c / name).mkdir()
    (c / "models/order.py").write_text("import cli.cli")
    (c / "resources/model.bin").write_bytes(b"weights")
    (c / "resources/unused.py").write_text("pass")
    (c / "storage/entity.py").write_text("pass")
    config = c / "pyproject.toml"
    config.write_text(
        config.read_text()
        .replace(
            "[tool.engineering]",
            '[tool.engineering]\ninclude=["storage"]\nexclude=["resources"]',
        )
        .replace(
            "[tool.engineering.modules]",
            '[tool.engineering.modules]\nmodels="domain:models"\nstorage="store"',
        )
        + "models=[]\nstorage=[]\n"
    )
    result = json.loads(tool("inspect_project", c, "--check", fail=True))
    assert any(
        "models/order.py:1" in err and "forbidden" in err for err in result["errors"]
    )
    assert (
        "storage.entity" in result["modules"]
        and "resources.unused" not in result["modules"]
    )
    (c / "models/order.py").write_text("pass")
    assert any("excluded Python" in err for err in result["errors"])
    config.write_text(
        config.read_text()
        .replace('exclude=["resources"]', "")
        .replace(
            "[tool.engineering.modules]",
            '[tool.engineering.modules]\nresources="utils"',
        )
        + "resources=[]\n"
    )
    audit = json.loads(tool("inspect_project", c, "--check"))
    assert not audit["style"]["review"], audit
    empty = WORK / "empty"
    empty.mkdir()
    (empty / "pyproject.toml").write_text("[tool.engineering.allowed]")
    assert "no Python modules" in tool("inspect_project", empty, "--check", fail=True)
    bad = a / "workflow/labels.py"
    original = bad.read_text()
    bad.write_text("import sys\nimport os\n\n\nprint(sys.version, os.name)\n")
    assert "I001" in run("ruff", "check", "--no-cache", bad, cwd=a, fail=True)
    bad.write_text("x=   'value'\n")
    run("ruff", "format", "--no-cache", "--check", bad, cwd=a, fail=True)
    bad.write_text(original)
    run("ruff", "format", "--check", "--no-cache", bad, cwd=a)
    run("ruff", "check", "--no-cache", bad, cwd=a)

    def reject(root, rel, text, reason):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        out = tool("inspect_project", root, "--check", fail=True)
        assert reason in out and rel in out, out
        path.unlink()

    def product_gate_case(relative, source, message, expand=False):
        bad = c / relative
        saved = config.read_text()
        assert not bad.exists()
        try:
            bad.write_text(source)
            if expand:
                config.write_text(
                    saved.replace('cli = ["workflow"]', 'cli = ["workflow", "api"]')
                )
            out = run(
                PY,
                "-B",
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-p",
                "test_architecture.py",
                cwd=c,
                fail=True,
            )
            assert "test_dependency_boundaries" in out and message in out, out
            assert relative in out or (expand and "cli -> api" in out), out
        finally:
            bad.unlink()
            if expand:
                config.write_text(saved)

    product_gate_case(
        "cli/leak.py", "import api.handler.labels", "forbidden dependency"
    )
    product_gate_case("api/leak.py", "import cli.cli", "forbidden dependency")
    product_gate_case(
        "cli/leak.py", "import api.handler.labels", "forbidden role direction", True
    )
    product_gate_case("api/leak.py", "import storage.entity", "forbidden dependency")
    product_gate_case(
        "workflow/leak.py", "from fastapi import HTTPException", "framework in core"
    )
    product_gate_case("models/leak.py", "import argparse", "framework in core")
    run(
        PY,
        "-B",
        "-m",
        "unittest",
        "discover",
        "-s",
        "tests",
        "-p",
        "test_architecture.py",
        cwd=c,
    )
    reject(
        b,
        "src/sample/cli/direct.py",
        "import sample.db.repository",
        "forbidden dependency",
    )
    reject(a, "nested/new/deep.py", "x=1", "unregistered")
    reject(
        b,
        "src/sample/workflow/reverse.py",
        "from ..cli import cli",
        "forbidden dependency",
    )
    reject(
        b,
        "src/sample/api/request/bad.py",
        "from ..handler import labels",
        "protocol depends on handler",
    )
    (a / "workflow/one.py").write_text("from . import two")
    reject(a, "workflow/two.py", "from . import one", "file cycle")
    reject(a, "workflow/reverse.py", "import cli.cli", "package cycle")
    init(a, "root", "cli,workflow,sqlite,postgresql", fail=True)
    init(WORK / "../escape", "root", "cli,workflow", fail=True)
    bad.write_text("custom")
    init(a, "root", "cli,workflow", fail=True)
    assert bad.read_text() == "custom"
    save(
        ruff=run("ruff", "--version").strip(),
        layouts=["root", "src installed offline"],
        cases=[
            "0.4.0 baseline missed workflow to cli",
            "detached root pytest + src wheel unittest: pass / forbidden dependency / restored, single gate",
            "conditional AGENTS and local design snapshot",
            "dry run",
            "idempotence",
            "cli ok/exit 2",
            "pure WSGI and ASGI detached tests, no CLI",
            "WSGI 200/400/404/405",
            "shared workflow spy: CLI/ASGI success and rejection, no call on protocol error",
            "CLI help/parse/runtime/interrupt and split streams",
            "src PostgreSQL + server import/help/port, root uvicorn loopback request, shutdown and rebind",
            "product test rejects CLI/API mutual access, widened policy, concrete storage, frameworks in core",
            "FastAPI 200/400/422",
            "models/include/exclude/empty",
            "sqlite commit/rollback",
            "I001",
            "format",
            "nested",
            "reverse relative",
            "protocol",
            "file cycle",
            "package cycle",
            "options",
            "path",
            "conflict",
        ],
        template_sha256=digest(json.dumps(snapshot(KIT / "assets/project")).encode()),
    )


def workspace():
    root = WORK / "clean"
    root.mkdir()
    (root / "README.md").write_text("existing")
    (root / "AGENTS.md").write_text("local")
    (root / "main.py").write_text("print(123)")
    (root / "verification").mkdir()
    (root / "verification/check.py").write_text("custom verifier")
    original = snapshot(root)
    tool("init_workspace", root, "--dry-run")
    assert original == snapshot(root)
    tool("init_workspace", root)
    restored = snapshot(root)
    assert all(restored[k] == v for k, v in original.items())
    assert all(k.startswith("plan/") for k in set(restored) - set(original))
    assert '"configured": false' in run(
        PY,
        "-I",
        "-B",
        "plan/tools/inspect_project.py",
        "--target",
        ".",
        "--check",
        cwd=root,
        fail=True,
    )
    assert "暂无" in run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=root)
    run(PY, "-I", "-B", "plan/tools/check.py", cwd=root)
    index = root / "plan/README.md"
    index.write_text("user task")
    before = snapshot(root)
    tool("init_workspace", root)
    assert before == snapshot(root)
    meta = root / "plan/workspace.json"
    rel = "plan/tools/session.py"
    script = root / rel
    local = root / "plan/tools/workspace.py"

    def maintain(*args, fail=False):
        return run(PY, "-I", "-B", local, *args, "--kit", KIT, cwd=root, fail=fail)

    custom = root / "plan/templates/task.md"
    custom.write_text("user")
    before = snapshot(root)
    assert "conflict" in maintain("upgrade", fail=True)
    assert before == snapshot(root)
    script.unlink()
    before = snapshot(root)
    maintain("repair", "--dry-run")
    assert before == snapshot(root)
    maintain("repair")
    assert digest(script.read_bytes()) == restored[rel] and custom.read_text() == "user"
    custom.write_bytes((KIT / "assets/workspace/plan/templates/task.md").read_bytes())
    before = snapshot(root)
    maintain("upgrade")
    assert before == snapshot(root) and index.read_text() == "user task"
    raw = meta.read_bytes()
    obj = json.loads(raw)
    obj["workspace_version"] = "9.0.0"
    meta.write_text(json.dumps(obj))
    maintain("upgrade", fail=True)
    meta.write_bytes(raw)
    export = WORK / "export"
    maintain("export", "--target", export, "--dry-run")
    assert not export.exists()
    maintain("export", "--target", export)
    assert [d.name for d in export.iterdir()] == ["plan"]
    maintain("export", "--target", export, fail=True)
    offline = WORK / "other machine"
    shutil.copytree(export, offline)
    detached = dict(os.environ, HOME=str(WORK / "offline-user"))
    status = run(
        PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=offline, env=detached
    )
    assert json.loads(status.splitlines()[0])["available"] is None
    (offline / "hello.py").write_text("pass")
    (offline / "pyproject.toml").write_text(
        '[tool.engineering.modules]\nhello="cli"\n[tool.engineering.allowed]\nhello=[]'
    )
    run(
        PY,
        "-I",
        "-B",
        "plan/tools/inspect_project.py",
        "--target",
        ".",
        "--check",
        cwd=offline,
        env=detached,
    )
    assert "暂无" in run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=offline)
    if shutil.which("ruff"):
        run(
            "ruff",
            "check",
            "--no-cache",
            "--target-version",
            "py312",
            "--line-length",
            "88",
            "--select",
            "E,F,I,UP,B,SIM",
            "plan/tools",
            "plan/tests",
            cwd=offline,
        )
    candidate = WORK / "candidate"
    candidate.mkdir()
    (candidate / "README.md").write_text("existing")
    backup = WORK / "private"
    manifest = dict(project="example", source="fixture", files={})
    for rel in [
        "plan/README.md",
        "tests/test_demo.py",
        "verification/reports/current/x/result.json",
    ]:
        f = backup / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(
            "current task"
            if rel.startswith("plan")
            else "{}"
            if rel.endswith("json")
            else "def test_demo(): assert True"
        )
        manifest["files"][rel] = digest(f.read_bytes())
    meta = backup / "manifest.json"
    meta.write_text(json.dumps(manifest))
    args = [
        "--backup",
        backup,
        "--source",
        "fixture",
        "--project",
        "example",
        "--sha256",
        digest(meta.read_bytes()),
    ]
    tool("init_workspace", candidate, *args, "--project", "other", fail=True)
    f.write_text("wrong")
    tool("init_workspace", candidate, *args, fail=True)
    assert not (candidate / "plan").exists()
    f.write_text("{}")
    tool("init_workspace", candidate, *args)
    assert all(snapshot(candidate)[k] == v for k, v in manifest["files"].items())
    assert "current task" in run(PY, "plan/tools/session.py", "show", cwd=candidate)
    p = candidate / "plan/tools/check.py"
    p.rename(candidate / "original")
    p.symlink_to(root / "AGENTS.md")
    tool("init_workspace", candidate, fail=True)
    sys.path.insert(0, str(KIT / "scripts"))
    import common

    example = WORK / "interrupted"
    real = os.open
    for exc in (PermissionError, KeyboardInterrupt):

        def broken(path, *args, **kw):
            if path == "second":
                raise exc()
            return real(path, *args, **kw)

        with patch.object(os, "open", side_effect=broken), contextlib.suppress(exc):
            common.apply(example, {"dir/a": b"a", "second": b"b"}, False)
        assert not example.exists()
    common.apply(example, {"dir/a": b"a", "second": b"b"}, False)
    assert len(snapshot(example)) == 2
    # Non-Python Go repo auto-selects general (plan + session) without inspect_project.py.
    go_repo = WORK / "go-repo"
    go_repo.mkdir()
    (go_repo / "go.mod").write_text("module example.com/demo\n\ngo 1.24.0\n")
    tool("init_workspace", go_repo)
    go_meta = json.loads((go_repo / "plan/workspace.json").read_text())
    assert go_meta["capabilities"] == ["plan", "session"]
    assert not (go_repo / "plan/tools/inspect_project.py").exists()
    run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=go_repo)
    run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=go_repo)
    # Non-Python Rust workspace auto-selects general (plan + session) without inspect_project.py.
    rs_repo = WORK / "rust-repo"
    rs_repo.mkdir()
    (rs_repo / "Cargo.toml").write_text('[workspace]\nmembers = []\n')
    tool("init_workspace", rs_repo)
    rs_meta = json.loads((rs_repo / "plan/workspace.json").read_text())
    assert rs_meta["capabilities"] == ["plan", "session"]
    assert not (rs_repo / "plan/tools/inspect_project.py").exists()
    run(PY, "-I", "-B", "plan/tools/workspace.py", "check", cwd=rs_repo)
    run(PY, "-I", "-B", "plan/tools/session.py", "list", cwd=rs_repo)
    save(
        committed_files=len(original),
        candidate="synthetic existing repository",
        cases=[
            "preview",
            "upgrade and custom conflicts",
            "repair preserves edits",
            "downgrade refused",
            "offline export + detached gate",
            "local session",
            "preserve custom",
            "no false pass",
            "backup identity and digest",
            "restore",
            "link",
            "injected PermissionError",
            "injected interrupt",
            "retry",
        ],
    )


if __name__ == "__main__":
    {"scaffold": scaffold, "workspace": workspace}[sys.argv[1]]()
