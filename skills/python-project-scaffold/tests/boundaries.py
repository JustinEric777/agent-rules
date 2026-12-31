"""Exercise the documented domain policy and deliberate violations."""

import json
import tomllib

from check import KIT, WORK, digest, save, tool

root = WORK / "domains"
doc = (KIT / "references/module-boundaries.md").read_text()
cfg = doc.split("```toml")[1].split("```")[0]
assert tomllib.loads(cfg)["tool"]["engineering"]["modules"]


def put(name, src):
    path = root / name
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(src)


put("pyproject.toml", cfg)
put("orders/public.py", "import logging\n__version__ = '1.0.0'\ndef get(): pass")
put("orders/internal.py", "def write(): pass")
put("shipping/public.py", "from orders.public import __version__, get")
put("workflow/use.py", "import shipping.public")


def validate(reason=None):
    result = json.loads(tool("inspect_project", root, "--check", fail=bool(reason)))
    if reason:
        assert any(reason in e for e in result["errors"]), result
    else:
        assert not result["errors"]


validate()
put("db/writer.py", "pass")
put("workflow/use.py", "from db.writer import save")
put(
    "pyproject.toml",
    cfg.replace('workflow = "workflow"', 'db = "db"\nworkflow = "workflow"').replace(
        "workflow = [", 'db = []\nworkflow = ["db",'
    ),
)
validate("role")
(root / "db/writer.py").unlink()
put("workflow/use.py", "import shipping.public")
put("pyproject.toml", cfg)
for stmt, reason in [
    ("from orders.internal import write", "public domain"),
    ("from orders.public import _write", "private"),
    ("from orders.public import __secret", "private"),
    ("from orders.public import *", "private"),
    ("import sqlite3", "driver"),
    ("port.execute('UPDATE orders SET status=2')", "direct write"),
    ("open('orders.txt','w')", "direct write"),
    ("path.open(mode='ab')", "direct write"),
    ("import fastapi", "framework"),
    ('path.write_text("other")', "direct write"),
]:
    put("shipping/public.py", stmt)
    validate(reason)
put("shipping/public.py", "import orders.public")
put("storage/snapshot.py", "import orders.internal")
validate("skipped Python")
(root / "storage/snapshot.py").unlink()
put("orders/extra.py", "import shipping.public")
put("pyproject.toml", cfg.replace("orders = []", 'orders = ["shipping"]'))
validate("context cycle")
put("orders/public.py", "import shipping.public")
trace = json.loads(tool("inspect_project", root, "--check", fail=True))
assert set(trace["cycles"]) == {"file", "owner", "package", "context"}
assert all("public.py:1" in path for path in trace["cycles"].values())
put("orders/public.py", "def get(): pass")
# Separate owners still collapse to a package and business context cycle.
put(
    "pyproject.toml",
    cfg.replace(
        "[tool.engineering.modules]",
        '[tool.engineering.modules]\n"orders.extra"="domain:orders"',
    ).replace(
        "[tool.engineering.allowed]",
        '[tool.engineering.allowed]\n"orders.extra"=["shipping"]',
    ),
)
result = json.loads(tool("inspect_project", root, "--check", fail=True))
assert len(result["errors"]) == 2, result
assert set(result["cycles"]) == {"package", "context"}, result
assert any("context cycle" in e for e in result["errors"])
# Move the extra module to an independent package: only the context cycles.
put("extra/public.py", "import shipping.public")
(root / "orders/extra.py").unlink()
put(
    "pyproject.toml",
    (root / "pyproject.toml").read_text().replace("orders.extra", "extra"),
)
result = json.loads(tool("inspect_project", root, "--check", fail=True))
assert len(result["errors"]) == 1 and "context cycle" in result["errors"][0], result
(root / "extra/public.py").unlink()
for config, reason in [
    (cfg.replace("root =", 'exclude=["workflow"]\nroot ='), "excluded Python"),
    (cfg.replace('workflow = "workflow"', 'workflow = "utils"'), "reserved role"),
    (cfg.replace("orders = []", 'orders = ["nope"]'), "unknown target"),
    (cfg.replace("domain:orders", "oops"), "invalid role"),
    (cfg.replace("orders = []", 'orders = ["workflow"]'), "role direction"),
    (cfg.replace('root = "."', 'root = "../"'), "unsafe source"),
    ("", "missing modules"),
]:
    put("pyproject.toml", config)
    if "unsafe" in reason:
        tool("inspect_project", root, "--check", fail=True)
    else:
        validate(reason)
put("pyproject.toml", cfg)
validate()
policy = (
    cfg
    + '\n[tool.engineering.entry_forbidden]\n"workflow.use"=["torch","orders.internal"]\n'
)
put("pyproject.toml", policy)
validate()
put("orders/public.py", "import torch.nn")
validate("entry workflow.use reaches torch")
put("orders/public.py", "def get(): pass")
put("workflow/use.py", "import torch")
validate("entry workflow.use reaches torch")
put("workflow/use.py", "import shipping.public")
put("orders/__init__.py", "import torch")
validate("entry workflow.use reaches torch")
(root / "orders/__init__.py").unlink()
put("pyproject.toml", policy.replace("workflow.use", "unknown"))
validate("invalid entry_forbidden")
put("pyproject.toml", policy)
put("orders/public.py", "import orders.internal")
validate("entry workflow.use reaches orders.internal")
put("orders/public.py", "def get(): pass")
validate()
put("utils/leaf.py", "import workflow.use")
leaf = cfg.replace(
    "[tool.engineering.modules]", "[tool.engineering.modules]\nutils='utils'"
)
leaf = leaf.replace(
    "[tool.engineering.allowed]", "[tool.engineering.allowed]\nutils=[]"
)
put("pyproject.toml", leaf)
validate("forbidden dependency")
put("utils/leaf.py", "import importlib\nimportlib.import_module(name)")
audit = json.loads(tool("inspect_project", root, "--check"))
assert audit["manual_review"]
put("utils/leaf.py", "")
validate()
# Interpreter version mismatch produces an actionable SyntaxError hint.
put("orders/public.py", "def bad(:\n")
put("pyproject.toml", '[project]\nrequires-python = ">=3.99"\n' + leaf)
syntax_err = json.loads(tool("inspect_project", root, "--check", fail=True))
assert not syntax_err["configured"] and ".venv/bin/python" in syntax_err["errors"][0]
put("orders/public.py", "import logging\n__version__ = '1.0.0'\ndef get(): pass")
put("pyproject.toml", leaf)
validate()

# 0.7.0 bird-trace-style layered roles, single-owner imports and backend isolation.
arch = WORK / "layered"
arch_cfg = """
[tool.engineering]
root = "."
package = ""
public = ["domain_a.public.*"]

[tool.engineering.modules]
"ai.pipeline" = "ai_pipeline"
"ai.model" = "ai_model"
"api.sdk" = "sdk_entry"
api = "api"
bootstrap = "bootstrap"
cli = "cli"
config = "config"
db = "db"
domain_a = "domain:alpha"
logging_mod = "logging"
schemas = "schemas"
task = "task"
workflow = "workflow"

[tool.engineering.allowed]
"ai.pipeline" = ["ai.model", "config", "logging_mod", "schemas"]
"ai.model" = ["config", "logging_mod", "schemas"]
"api.sdk" = ["ai.pipeline", "config", "logging_mod", "schemas"]
api = ["bootstrap", "config", "logging_mod", "schemas", "workflow"]
bootstrap = ["ai.pipeline", "config", "db", "domain_a", "logging_mod", "schemas", "task", "workflow"]
cli = ["bootstrap", "config", "logging_mod", "workflow"]
config = ["schemas"]
db = ["config", "domain_a", "logging_mod", "schemas", "task"]
domain_a = ["logging_mod", "schemas", "task"]
logging_mod = ["config", "schemas"]
schemas = []
task = ["logging_mod", "schemas"]
workflow = ["ai.pipeline", "config", "domain_a", "logging_mod", "schemas", "task"]

[tool.engineering.single_owner_imports]
"sqlite3" = ["db.connection"]
"importlib.import_module" = ["ai.model.factory"]

[tool.engineering.isolated_packages]
"ai.model.shared" = ["onnxruntime", "rknn"]
"ai.model.onnx" = ["ai.model.rk3588"]
"ai.model.rk3588" = ["ai.model.onnx"]
"""


def put_arch(name, src):
    path = arch / name
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(src)


def check_arch(reason=None):
    res = json.loads(tool("inspect_project", arch, "--check", fail=bool(reason)))
    if reason:
        assert any(reason in e for e in res["errors"]), res
    else:
        assert not res["errors"], res
    return res


put_arch("pyproject.toml", arch_cfg)
put_arch("schemas/dto.py", "X = 1\n")
put_arch("config/settings.py", "from schemas.dto import X\n")
put_arch("logging_mod/logger.py", "from config.settings import X\n")
put_arch("task/lease.py", "from logging_mod.logger import X\n")
put_arch("domain_a/public/api.py", "from task.lease import X\n")
put_arch("domain_a/internal.py", "SECRET = 1\n")
put_arch("db/connection.py", "import sqlite3\nfrom config.settings import X\n")
put_arch("db/repo.py", "from domain_a.public.api import X\n")
put_arch("ai/model/shared/prep.py", "from schemas.dto import X\n")
put_arch("ai/model/factory.py", "import importlib\ndef make(n): return importlib.import_module(n)\n")
put_arch("ai/model/onnx/det.py", "from ai.model.shared.prep import X\n")
put_arch("ai/model/rk3588/det.py", "from ai.model.shared.prep import X\n")
put_arch("ai/pipeline/detect.py", "from ai.model.factory import make\n")
put_arch("workflow/use.py", "from ai.pipeline.detect import make\nfrom domain_a.public.api import X\n")
put_arch("bootstrap.py", "from db.repo import X\nfrom workflow.use import make\n")
put_arch("api/app.py", "from bootstrap import make\nfrom config.settings import X\n")
put_arch("api/sdk.py", "from ai.pipeline.detect import make\n")
put_arch("cli/cli.py", "from pathlib import Path\nfrom bootstrap import make\nPath('out.txt').write_text('ok')\n")
clean_res = check_arch()
assert any("file write write_text in cli" in note for note in clean_res["manual_review"])
# Negative checks for single-owner imports, isolated backends, ai_model outlet and SQL in cli.
for rel, bad, expected_err in [
    ("db/repo.py", "import sqlite3\n", "restricted to db.connection"),
    ("workflow/use.py", "import importlib\nimportlib.import_module('x')\n", "restricted to ai.model.factory"),
    ("workflow/use.py", "from ai.model.factory import make\n", "forbidden dependency"),
    ("ai/model/shared/prep.py", "import onnxruntime\n", "isolated package ai.model.shared"),
    ("ai/model/onnx/det.py", "import ai.model.rk3588.det\n", "isolated package ai.model.onnx"),
    ("cli/cli.py", "cur.execute('INSERT INTO t VALUES (1)')\n", "direct write execute"),
]:
    prev = (arch / rel).read_text()
    put_arch(rel, bad)
    check_arch(expected_err)
    put_arch(rel, prev)
check_arch()

save(
    cases=[
        "documented config",
        "allowed bypass",
        "private contract",
        "driver",
        "framework",
        "foreign write / SQL / open",
        "skipped storage",
        "domain cycle without file or package cycle",
        "exclude",
        "reserved role",
        "unknown target",
        "invalid role",
        "unsafe source",
        "empty rules",
        "entry closure direct, transitive, initializer, invalid, restored",
    ],
    checker=digest((KIT / "scripts/inspect_project.py").read_bytes()),
)
