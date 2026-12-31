"""Offline installer checks. Every write is under an isolated temporary HOME."""

import fcntl
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install  # noqa: E402


class InstallTests(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory(prefix="rules smoke ")
        self.addCleanup(area.cleanup)
        self.home = Path(area.name)
        self.base = self.home / ".agents"
        self.dest = self.base / "skills"
        self.state = self.base / install.STATE
        self.env = dict(os.environ, HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1")

    def call(self, *args, fail=False, split=False):
        proc = subprocess.run(
            [sys.executable, "-I", "-B", *args],
            cwd=self.home,
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode == 0, not fail, proc.stderr + proc.stdout)
        return proc if split else proc.stdout

    def test_portable_workspace(self):
        script = ROOT / "install.py"
        self.call(script, "--dry-run")
        self.assertFalse(self.base.exists())
        self.call(script)
        self.assertEqual({p.name for p in self.dest.iterdir()}, set(install.SKILLS))
        before = self.state.stat().st_mtime_ns
        result = json.loads(self.call(script))
        self.assertEqual(set(result["skills"].values()), {"keep"})
        self.assertEqual(before, self.state.stat().st_mtime_ns)
        project = self.home / "existing"
        project.mkdir()
        (project / "README.md").write_text("project")
        init = self.dest / "engineering-workspace/scripts/init_workspace.py"
        self.call(init, "--target", project)
        self.assertEqual((project / "README.md").read_text(), "project")
        self.assertEqual(set(p.name for p in project.iterdir()), {"README.md", "plan"})
        self.assertFalse(
            (project / "plan/active").exists()
            and list((project / "plan/active").iterdir())
        )
        before_audit = install.fingerprint(project)
        self.assertEqual(
            json.loads(
                self.call(
                    self.dest / "python-project-engineering/scripts/audit.py",
                    "--target",
                    project,
                )
            )["configured"],
            False,
        )
        self.assertEqual(install.fingerprint(project), before_audit)
        self.dest.rename(self.home / "detached")
        tools = project / "plan/tools"
        for cmd in (["workspace.py", "check"], ["session.py", "list"]):
            proc = subprocess.run(
                [sys.executable, "-I", "-B", tools / cmd[0], cmd[1]],
                cwd=project,
                env=self.env,
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            if cmd[0] == "session.py":
                self.assertEqual(proc.stdout.strip(), "暂无活跃任务")

    def test_conflicts_and_lock(self):
        other = self.dest / "unrelated"
        other.mkdir(parents=True)
        (other / "SKILL.md").write_text("private")
        name = install.SKILLS[-1]
        local = self.dest / name
        local.symlink_to(other)
        self.call(ROOT / "install.py", fail=True)
        self.assertFalse(self.state.exists())
        local.unlink()
        local.mkdir()
        (local / "SKILL.md").write_text("custom")
        self.call(ROOT / "install.py", fail=True)
        self.assertEqual(set(self.dest.iterdir()), {other, local})
        self.assertEqual((local / "SKILL.md").read_text(), "custom")
        (local / "SKILL.md").unlink()
        local.rmdir()
        fd = os.open(self.home, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            self.call(ROOT / "install.py", fail=True)
            self.assertFalse(self.state.exists())
        finally:
            os.close(fd)
        self.call(ROOT / "install.py")
        self.assertEqual((other / "SKILL.md").read_text(), "private")
        (local / "SKILL.md").write_text("my change")
        self.call(ROOT / "install.py", fail=True)
        self.assertEqual((local / "SKILL.md").read_text(), "my change")

    def test_updates_and_rollback(self):
        clone = self.home / "checkout"
        shutil.copytree(install.SOURCE, clone / "skills")
        shutil.copy(ROOT / "install.py", clone)
        shutil.copy(ROOT / "distribution.txt", clone)
        self.call(clone / "install.py")
        old = self.state.read_bytes()
        for name in install.SKILLS[:2]:
            page = clone / "skills" / name / "SKILL.md"
            page.write_text(page.read_text() + "\nUpdated.\n")
        rename = Path.rename

        def fail_second(src, dst):
            if src.parent.name == "new" and src.name == install.SKILLS[1]:
                raise OSError("injected")
            return rename(src, dst)

        with (
            patch.object(Path, "rename", fail_second),
            self.assertRaisesRegex(OSError, "injected"),
        ):
            install.install(clone / "skills", self.base, False)
        self.assertEqual(old, self.state.read_bytes())
        self.assertEqual(
            install.fingerprint(self.dest),
            install.fingerprint(install.SOURCE, source=True),
        )
        result = self.call(clone / "install.py", split=True)
        actions = json.loads(result.stdout)["skills"]
        for name in install.SKILLS[:2]:
            self.assertEqual(actions[name], "update")
        previous = next(
            path
            for path in self.base.glob(".agent-rules-*/previous")
            if str(path) in result.stderr
        )
        self.assertIn(str(previous), result.stderr)
        self.assertEqual(
            (previous / install.SKILLS[0] / "SKILL.md").read_bytes(),
            (install.SOURCE / install.SKILLS[0] / "SKILL.md").read_bytes(),
        )
        self.assertEqual((previous / install.STATE).read_bytes(), old)
        self.assertEqual(
            install.fingerprint(self.dest), install.fingerprint(clone / "skills")
        )
        self.assertTrue(
            any(
                (p / install.SKILLS[0] / "SKILL.md").exists()
                and (p / install.STATE).read_bytes() == old
                for p in self.base.glob(".agent-rules-*/previous")
            )
        )

    def test_retired_removal_and_rollback(self):
        self.call(ROOT / "install.py")
        state = json.loads(self.state.read_text())
        retired = install.RETIRED_USER_SKILLS[:2]
        for name in retired:
            folder = self.dest / name
            folder.mkdir()
            (folder / "SKILL.md").write_text(f"---\nname: {name}\n---\n")
            state[name] = install.fingerprint(folder)
        old_bytes = (json.dumps(state, indent=2, sort_keys=True) + "\n").encode()
        self.state.write_bytes(old_bytes)
        before_dest = install.fingerprint(self.dest)
        rename = Path.rename

        def fail_second_remove(src, dst):
            if src == self.dest / retired[1] and dst.parent.name == "previous":
                raise OSError("injected-remove")
            return rename(src, dst)

        with (
            patch.object(Path, "rename", fail_second_remove),
            self.assertRaisesRegex(OSError, "injected-remove"),
        ):
            install.install(install.SOURCE, self.base, False)
        self.assertEqual(self.state.read_bytes(), old_bytes)
        self.assertEqual(install.fingerprint(self.dest), before_dest)
        for name in retired:
            self.assertTrue((self.dest / name).is_dir())

        result = self.call(ROOT / "install.py", split=True)
        actions = json.loads(result.stdout)["skills"]
        for name in install.SKILLS:
            self.assertEqual(actions[name], "keep")
        for name in retired:
            self.assertEqual(actions[name], "remove")
            self.assertFalse((self.dest / name).exists())
        previous = next(
            path
            for path in self.base.glob(".agent-rules-*/previous")
            if str(path) in result.stderr
        )
        self.assertEqual((previous / install.STATE).read_bytes(), old_bytes)
        for name in retired:
            self.assertEqual(
                (previous / name / "SKILL.md").read_text(),
                f"---\nname: {name}\n---\n",
            )
        self.assertEqual(set(json.loads(self.state.read_text())), set(install.SKILLS))


if __name__ == "__main__":
    unittest.main()
