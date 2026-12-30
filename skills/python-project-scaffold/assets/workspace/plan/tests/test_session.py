import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "local_session", Path(__file__).resolve().parents[1] / "tools/session.py"
)
session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(session)


@pytest.mark.parametrize(
    "source", ["startup", "resume", "clear", "compact", "fork", "new", None, "unknown"]
)
def test_no_automatic_context(source):
    result = subprocess.run(
        [sys.executable, "-I", "-B", session.__file__],
        input=json.dumps(
            dict(hook_event_name="SessionStart", source=source, cwd=str(Path.cwd()))
        ),
        text=True,
        capture_output=True,
        check=True,
    )
    assert json.loads(result.stdout) == {}


def test_no_broad_registration():
    path = session.ROOT / ".codex/hooks.json"
    if path.exists():
        assert not any(
            name
            in json.dumps(json.loads(path.read_text())["hooks"].get("SessionStart", []))
            for name in ("session.py", "session_start.py")
        )


def test_explicit_read(tmp_path):
    root = tmp_path / "isolated"
    index = root / session.INDEX_PATH
    index.parent.mkdir(parents=True)
    script = root / "plan/tools/session.py"
    script.parent.mkdir()
    script.write_bytes(Path(session.__file__).read_bytes())
    index.write_text("[导入](task.md)")
    (index.parent / "task.md").write_text(
        "保留原件以便回退，下一步检查 [收据](result.json)"
    )
    (index.parent / "result.json").write_text('{"case":"import"}')
    for cwd in [root, index.parent]:
        output = subprocess.check_output(
            [sys.executable, "-I", "-B", script, "show"], cwd=cwd, text=True
        )
        assert output.strip() == index.read_text()
        task = index.parent / output.split("(")[1].split(")")[0]
        assert "回退" in task.read_text()
        assert (
            json.loads(
                (task.parent / task.read_text().split("(")[1].split(")")[0]).read_text()
            )["case"]
            == "import"
        )
    (index.parent / ".git").touch()
    assert not session.read_index(index.parent, root)


def test_bad_paths(tmp_path):
    root = tmp_path / "repo"
    index = root / session.INDEX_PATH
    index.parent.mkdir(parents=True)
    other = tmp_path / "outside.md"
    other.write_text("outside marker")
    assert not session.read_index(root, root)
    index.symlink_to(other)
    assert not session.read_index(root, root)
    index.unlink()
    for data in [b"", b"  ", b"x" * (session.MAX_INDEX_BYTES + 1), b"\xff"]:
        index.write_bytes(data)
        assert not session.read_index(root, root)
    index.write_text("local")
    assert not session.read_index(tmp_path, root)
    index.parent.rename(tmp_path / "other")
    index.parent.symlink_to(tmp_path / "other")
    assert not session.read_index(root, root)
