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
put("orders/public.py", "def get(): pass")
put("orders/internal.py", "def write(): pass")
put("shipping/public.py", "from orders.public import get")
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
