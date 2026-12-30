"""Exercise the actual tools on a private, disposable local checkout."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

PLAN = Path(__file__).resolve().parents[1]
TEMPLATE = (PLAN / "templates/task.md").read_text()


@pytest.fixture
def root(tmp_path):
    p = tmp_path / "plan"
    (p / "tools").mkdir(parents=True)
    for name in ("check.py", "session.py"):
        shutil.copyfile(PLAN / "tools" / name, p / "tools" / name)
    (p / "workspace.json").write_text(
        json.dumps(dict(schema_version=1, workspace_version="0.5.0"))
    )
    (p / "README.md").write_text("# 当前任务\n")
    return tmp_path


def invoke(root, *args, fail=False):
    def state():
        return {
            p: p.read_bytes()
            for p in root.rglob("*")
            if p.is_file() and not p.is_symlink()
        }

    before = state()
    proc = subprocess.run(
        [
            sys.executable,
            "-I",
            "-B",
            root / "plan/tools" / ("session.py" if args else "check.py"),
            *args,
        ],
        cwd=root,
        text=True,
        capture_output=True,
    )
    assert (proc.returncode != 0) == fail, proc.stdout + proc.stderr
    assert state() == before
    return proc.stdout + proc.stderr


def test_lifecycle(root):
    plan = root / "plan"
    assert "暂无" in invoke(root, "list")
    assert not list(plan.glob("active/*"))
    snap = plan / "snapshot.md"
    snap.write_text("原快照")
    index = plan / "README.md"
    task = plan / "active/batch-export.md"
    task.parent.mkdir()
    task.write_text(
        TEMPLATE.replace("交付目标", "批量导出")
        + "\n```md\n## 当前续接检查点\n[x](missing.md)\n```\n"
    )
    invoke(root, fail=True)
    index.write_text("[导出](active/batch-export.md#当前续接检查点)\n")
    for area in ("storage", "export"):
        p = plan / "areas" / f"{area}.md"
        p.parent.mkdir(exist_ok=True)
        p.write_text("[同一次交付](../active/batch-export.md)")
        index.write_text(index.read_text() + f"[{area}](areas/{area}.md)\n")
    stale = task.read_text()
    task.write_text(stale + "并行修改")
    assert task.read_text() != stale
    task.write_text(task.read_text().replace("当前阶段与目标", "追加重试"))
    other = task.with_name("storage-migration.md")
    other.write_text(TEMPLATE + "备份失败则停止，保留原库以回退")
    index.write_text(index.read_text() + "[迁移](active/storage-migration.md)\n")
    assert len(json.loads(invoke(root))["tasks"]) == 2
    assert "batch-export" in invoke(root, "show", "--area", "storage")
    summary = invoke(root, "show", "batch-export")
    assert "追加重试" in summary and "并行修改" not in summary
    invoke(root, "show", "../storage", fail=True)
    assert "并行修改" in task.read_text()
    archive = plan / "archive/2026" / task.name
    archive.parent.mkdir(parents=True)
    task.write_text(task.read_text() + "\n决定保留原件，重试复用任务键。")
    task.rename(archive)
    for p in (plan / "areas").glob("*.md"):
        p.write_text(p.read_text().replace("active/", "archive/2026/"))
    (plan / "archive/README.md").write_text("[导出](2026/batch-export.md)")
    index.write_text("\n".join(index.read_text().splitlines()[1:]))
    assert "重试复用" in archive.read_text() and snap.read_text() == "原快照"
    assert invoke(root, "list").strip() == "storage-migration"
    assert len(json.loads(invoke(root))["tasks"]) == 1


@pytest.mark.parametrize("size", [6143, 6144, 8192, 8193])
def test_bytes(root, size):
    (root / "plan/README.md").write_text("中" + "a" * (size - 3))
    out = invoke(root, fail=size > 8192)
    if size <= 8192:
        assert bool(json.loads(out)["warnings"]) == (size >= 6144)


def test_malformed(root):
    plan = root / "plan"
    path = plan / "active/example.md"
    path.parent.mkdir()
    (plan / "README.md").write_text("[例](active/example.md)")
    for tail in [
        "\n## 当前续接检查点",
        "\n[证据](result.json)",
        "\n[越界](../../../README.md)",
    ]:
        path.write_text(TEMPLATE + tail)
        invoke(root, fail=True)
    path.write_text(TEMPLATE.replace("状态与阶段", "状态 已关闭"))
    invoke(root, fail=True)
    path.write_text(TEMPLATE + "[证据](result.json)")
    (path.parent / "result.json").write_text("{")
    invoke(root, fail=True)
    (path.parent / "result.json").write_text('{"status":"failed"}')
    assert json.loads(invoke(root))["warnings"]
    path.unlink()
    path.symlink_to(plan / "README.md")
    invoke(root, "show", "example", fail=True)


def test_active_waiting_and_archive(root):
    plan = root / "plan"
    index = plan / "README.md"
    (plan / "active").mkdir()
    first = plan / "active/one.md"
    later = plan / "active/two.md"
    first.write_text(TEMPLATE.replace("状态与阶段", "执行中，唯一入口"))
    later.write_text(TEMPLATE.replace("状态与阶段", "等待用户路径"))
    a = "[一](active/one.md#当前续接检查点)"
    b = "[二](active/two.md#当前续接检查点)"
    index.write_text(f"## 活跃任务\n{a}\n## 待外部条件\n{b}\n")
    assert invoke(root, "list").splitlines() == ["one", "two [待外部条件]"]
    assert "唯一入口" in invoke(root, "show", "one")
    assert "等待用户路径" in invoke(root, "show", "two")
    index.write_text(f"| 活跃任务 | {a} |\n| 待外部条件 | {b} |")
    assert invoke(root, "list").splitlines() == ["one", "two [待外部条件]"]
    index.write_text(f"## 活跃任务\n{a}\n{b}")
    assert invoke(root, "list").splitlines() == ["one", "two"]
    assert invoke(root, "show").strip() == index.read_text()
    index.write_text(f"{a}\n{b}\n## 待外部条件\n{b}")
    assert "同时登记" in invoke(root, fail=True)
    invoke(root, "list", fail=True)
    (plan / "archive").mkdir()
    first.rename(plan / "archive" / first.name)
    invoke(root, fail=True)
    index.write_text(f"## 待外部条件\n{b}\n")
    assert invoke(root, "list").strip() == "two [待外部条件]"
    invoke(root, "show", "one", fail=True)
    invoke(root)
    index.unlink()
    invoke(root, "list", fail=True)
