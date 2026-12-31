"""Compare the working tree, Git's publishable paths and the actual installers."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install  # noqa: E402


def git_paths(root, *args):
    data = subprocess.check_output(["git", "-C", root, *args, "-z"])
    return {os.fsdecode(p) for p in data.split(b"\0") if p}


def check_git(root):
    disk = install.check_tree(root)
    files = git_paths(root, "ls-files", "--cached", "--others", "--exclude-standard")
    # Unstaged removals remain in ls-files until the maintainer stages them.
    # Only accept paths removed from the reviewed distribution in the same diff.
    deleted = git_paths(root, "ls-files", "--deleted")
    if deleted:
        prior = subprocess.check_output(
            ["git", "-C", root, "show", ":distribution.txt"], text=True
        )
        retired = set(prior.splitlines()) - disk
        if not deleted <= retired or any(os.path.lexists(root / n) for n in deleted):
            raise ValueError("未同步撤销分发的 Git 路径")
        files -= deleted
    if files != disk:
        raise ValueError(f"Git 与磁盘不一致 {min(files ^ disk)}")
    staged = git_paths(root, "diff", "--cached", "--name-only", "--no-renames")
    changed = git_paths(root, "diff", "--name-only", "--no-renames")
    conflicts = git_paths(root, "ls-files", "--unmerged")
    if conflicts or staged & changed:
        raise ValueError("存在冲突或暂存后继续修改的文件，请核对索引")
    return disk


def snapshot(root):
    return {
        str(p.relative_to(root)): p.read_bytes() for p in root.rglob("*") if p.is_file()
    }


class DistributionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="agent rules ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "home"
        self.home.mkdir()
        self.repo = self.root / "export"
        self.env = dict(os.environ, HOME=str(self.home), PYTHONDONTWRITEBYTECODE="1")
        for name in sorted(install.check_tree(ROOT)):
            dest = self.repo / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, dest)
        self.kit = self.repo / "skills" / install.WORKSPACE_SKILL
        self.py_kit = self.repo / "skills/python-project-engineering"

    def invoke(self, *args, fail=False, cwd=None, split=False):
        result = subprocess.run(
            [sys.executable, "-B", *args],
            cwd=cwd or self.home,
            env=self.env,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode != 0, fail, result.stderr)
        if split:
            return result
        return result.stderr if fail else result.stdout + result.stderr

    def denied(self, reason):
        for flags in (["--dry-run"], []):
            error = self.invoke("-I", self.repo / "install.py", *flags, fail=True)
            self.assertIn(reason, error)
            self.assertNotIn("SYNTHETIC_CANARY", error)
            self.assertFalse((self.home / ".agents").exists())

    def test_disk_and_documentation(self):
        self.assertEqual(install.check_tree(self.repo), install.approved(ROOT))
        zh, en = [
            (self.repo / name).read_text() for name in ("README.md", "README.en.md")
        ]
        self.assertEqual(*[re.findall(r"```bash(.*?)```", s, re.S) for s in (zh, en)])
        for name in install.ROOT_FILES:
            if name.endswith(".md"):
                page = self.repo / name
                for link in re.findall(r"\]\(([^)]+)\)", page.read_text()):
                    if "://" not in link:
                        target = (page.parent / link.split("#")[0]).resolve()
                        self.assertTrue(
                            target.is_relative_to(self.repo) and target.exists(), name
                        )
        for name in ("plan/active/history.md", "docs/private.yml", "data.sqlite"):
            path = self.repo / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.touch()
            with self.assertRaisesRegex(ValueError, "未登记"):
                install.check_tree(self.repo)
            path.unlink()
            if name.startswith("plan/"):
                path.parent.rmdir()
                path.parent.parent.rmdir()
        install.check_tree(self.repo)

    @unittest.skipUnless((ROOT / ".git").exists(), "offline copy without Git metadata")
    def test_git_candidate(self):
        self.assertEqual(check_git(ROOT), install.approved(ROOT))

    @unittest.skipUnless(shutil.which("git"), "Git not installed")
    def test_git_ignored_input(self):
        subprocess.run(["git", "init", "-q", self.repo], check=True, env=self.env)
        ignore = self.repo / ".gitignore"
        original = ignore.read_text()
        ignore.write_text(original + "\n**/assets/project/*.in\n")
        with self.assertRaisesRegex(ValueError, "Git 与磁盘不一致"):
            check_git(self.repo)
        ignore.write_text(original)
        check_git(self.repo)

    def test_migration_integrity(self):
        folder = self.kit / "assets/migrations"
        old = folder / "0.7.0.json"
        content = old.read_bytes()
        old.unlink()
        self.denied("缺少分发文件")
        old.write_bytes(content.replace(b'"0.7.0"', b'"0.7.99"'))
        self.denied("迁移摘要不匹配")
        old.write_bytes(content.replace(b'"plan/tools/check.py": "', b'"plan/tools/check.py": "0'))
        self.denied("迁移摘要不匹配")
        old.write_bytes(content)
        extra = folder / "0.7.99.json"
        extra.write_bytes(content)
        self.denied("未登记文件")
        manifest = self.repo / "distribution.txt"
        paths = manifest.read_text().splitlines() + [
            extra.relative_to(self.repo).as_posix()
        ]
        manifest.write_text("\n".join(sorted(paths)) + "\n")
        self.denied("迁移资产与登记不一致")

    def test_release_window(self):
        """Review these expectations against the release history before rotating."""
        target = "1.0.0"
        expected = {"0.7.0"}
        for name in install.VERSIONED_SKILLS:
            version = self.repo / "skills" / name / "assets/VERSION"
            self.assertEqual(version.read_text().strip(), target, name)

        # Import the isolated kit so the real loader chooses the previous series.
        probe = """
import json
import sys
sys.path.insert(0, sys.argv[1])
import init_workspace as kit
target = (kit.BASE / "assets/VERSION").read_text().strip()
loaded = {v: kit.trusted_release(v, target)["workspace_version"] for v in kit.MIGRATIONS}
print(json.dumps(loaded))
"""
        result = self.invoke("-I", "-c", probe, self.kit / "scripts", split=True)
        self.assertEqual(json.loads(result.stdout), {v: v for v in expected})
        folder = self.kit / "assets/migrations"
        assets = {folder / f"{v}.json" for v in expected}
        self.assertEqual(set(folder.iterdir()), assets)
        listed = (self.repo / "distribution.txt").read_text().splitlines()
        prefix = folder.relative_to(self.repo).as_posix() + "/"
        self.assertEqual(
            [name for name in listed if name.startswith(prefix)],
            sorted(path.relative_to(self.repo).as_posix() for path in assets),
        )

    def test_window(self):
        sample = """
import sys
sys.path.insert(0, sys.argv[1])
from init_workspace import supported, MIGRATIONS
assert set(MIGRATIONS) == {"0.7.0"}
pins = set(MIGRATIONS) | {"0.6.0","0.8.0","1.0.0","1.0.2","1.0.10","1.0.12","1.0.02"}
def allowed(v):
    return supported(v, "1.0.10", (0,7), pins)
assert all(allowed(v) for v in ("0.7.0","1.0.0","1.0.2"))
assert not any(allowed(v) for v in ("0.6.0","0.8.0","0.7.99","1.0.10","1.0.12","1.0.02"))
assert supported("0.7.0","1.0.0",(0,7),pins)
assert not supported("0.6.0","1.0.0",(0,7),pins)
"""
        self.invoke("-I", "-c", sample, self.kit / "scripts")

    def test_fail_before_install(self):
        for path in (
            self.kit / "business.py",
            self.kit / "private.yaml",
            self.kit / ".env",
        ):
            path.write_text("SYNTHETIC_CANARY")
            self.denied("未登记文件")
            path.unlink()
        cache = self.kit / "__pycache__"
        cache.mkdir()
        (cache / "settings.yaml").write_text("SYNTHETIC_CANARY")
        self.denied("异常缓存文件")
        (cache / "settings.yaml").unlink()
        cache.rmdir()
        listing = self.repo / "distribution.txt"
        original_list = listing.read_text()
        listing.write_text(
            "".join(
                sorted(
                    original_list.splitlines(True)
                    + [
                        f"skills/{install.SKILLS[0]}/assets/workspace/plan/active/history.md\n"
                    ]
                )
            )
        )
        self.denied("不允许的分发路径")
        listing.write_text(original_list)
        extra = self.repo / "skills/unreviewed"
        extra.mkdir()
        self.denied("未登记目录")
        extra.rmdir()
        page = self.kit / "SKILL.md"
        original = page.read_bytes()
        page.unlink()
        page.symlink_to(self.home)
        self.denied("链接或挂载")
        page.unlink()
        page.write_bytes(original)
        for name, marker in (
            ("scripts/common.py", "api_key" + ' = "SYNTHETIC_CANARY"'),
            (
                self.py_kit / "assets/project/labels.py.in",
                "environment" + ": production",
            ),
            (
                self.py_kit / "agents/openai.yaml",
                "password" + ": SYNTHETIC_CANARY",
            ),
            ("references/engineering.md", "/ho" + "me/SYNTHETIC_CANARY/local"),
        ):
            file = self.kit / name
            data = file.read_bytes()
            file.write_text(marker)
            self.denied("疑似私有内容")
            file.write_bytes(data)
        template = self.kit / "assets/workspace/plan/templates/task.md"
        template.unlink()
        self.denied("缺少分发文件")
        shutil.copy2(ROOT / template.relative_to(self.repo), template)
        self.invoke("-I", self.repo / "install.py", "--dry-run")

    def test_offline_install_and_generated_project(self):
        (self.kit / "__pycache__").mkdir()
        (self.kit / "__pycache__/cache.pyc").touch()
        expected = {
            name.removeprefix("skills/")
            for name in install.approved(ROOT)
            if name.startswith("skills/")
        }
        result = json.loads(self.invoke("-I", self.repo / "install.py"))
        self.assertEqual(set(result["skills"].values()), {"add"})
        installed = self.home / ".agents/skills"
        self.assertEqual(
            snapshot(installed),
            {f: (self.repo / "skills" / f).read_bytes() for f in expected},
        )
        self.repo.rename(self.root / "detached-source")
        py_scripts = installed / "python-project-engineering/scripts"
        ws_scripts = installed / install.WORKSPACE_SKILL / "scripts"
        project = self.root / "minimal"
        project.mkdir()
        self.invoke(
            py_scripts / "init_project.py",
            "--target",
            project,
            "--name",
            "minimal",
            "--python",
            "3.12",
            "--features",
            "cli,workflow",
        )
        product = snapshot(project)
        rules = product["AGENTS.md"].decode()
        self.assertNotIn(r"\n", rules)
        self.assertNotIn("{entries}", rules)
        self.assertIn('`python -m cli.cli " demo "`', rules)
        self.assertIn("verify: fmt lint test arch", product["Makefile"].decode())
        pyproject = product["pyproject.toml"].decode()
        self.assertIn("[tool.mypy]", pyproject)
        self.assertIn("[tool.pyright]", pyproject)
        self.invoke("-I", ws_scripts / "init_workspace.py", "--target", project)
        files = snapshot(project)
        self.assertEqual(
            product, {k: v for k, v in files.items() if not k.startswith("plan/")}
        )
        self.assertFalse(
            any(
                k.startswith(
                    (
                        "orders/",
                        "fulfillment/",
                        "db/",
                        "plan/active/",
                        "plan/archive/",
                        "plan/areas/",
                    )
                )
                or "fixtures/" in k
                for k in files
            )
        )
        for name, data in files.items():
            if name.endswith((".py", ".sql")):
                self.assertNotRegex(
                    data,
                    rb"(?i)\b(?:order_states|shipments|OrderState|register_order)\b",
                )
        installed.rename(self.root / "detached-skills")
        self.invoke("-I", project / "plan/tools/workspace.py", "check", cwd=project)
        output = self.invoke(
            "-m", "unittest", "discover", "-s", "tests", "-v", cwd=project
        )
        self.assertRegex(output, r"test_dependency_boundaries .*? \.\.\. ok")
        self.assertIn("demo", self.invoke("-m", "cli.cli", " demo ", cwd=project))

    def test_compatibility_and_preview(self):
        required = self.py_kit / "assets/VERSION"
        audit = self.py_kit / "scripts/audit.py"
        current = required.read_text().strip()
        required.unlink()
        self.denied("缺少分发文件")
        audit.write_text(audit.read_text() + f'\n# legacy != "{current}"\n')
        for version in ("0.0.0", current + "#comment"):
            required.write_text(version)
            self.denied("版本不匹配")
            self.assertIn(
                "matching", self.invoke("-I", audit, "--target", self.home, fail=True)
            )
        required.write_text(current)
        # Simulated 0.7.0 user home (with retired user skills in state + dirs) upgrades cleanly to 1.0.0.
        legacy_skills = self.home / ".agents/skills"
        for old_name in install.RETIRED_USER_SKILLS:
            (legacy_skills / old_name).mkdir(parents=True)
            (legacy_skills / old_name / "SKILL.md").write_text(
                f"---\nname: {old_name}\n---\n"
            )
        (legacy_skills / "python-project-scaffold/assets").mkdir(parents=True)
        (legacy_skills / "python-project-scaffold/assets/VERSION").write_text("0.7.0\n")
        old_state = {
            old_name: install.fingerprint(legacy_skills / old_name)
            for old_name in install.RETIRED_USER_SKILLS
        }
        old_state_bytes = json.dumps(old_state).encode()
        (self.home / ".agents" / install.STATE).write_bytes(old_state_bytes)
        retired_before = {
            old_name: snapshot(legacy_skills / old_name)
            for old_name in install.RETIRED_USER_SKILLS
        }
        pre = subprocess.run(
            [sys.executable, "-I", "-B", self.repo / "install.py", "--dry-run"],
            capture_output=True,
            text=True,
            env=self.env,
        )
        self.assertEqual(pre.returncode, 0, pre.stderr)
        pre_data = json.loads(pre.stdout)
        self.assertEqual(pre_data["installed_version"], "0.7.0")
        self.assertEqual(pre_data["version"], "1.0.0")
        self.assertEqual(pre_data["version_change"], "upgrade")
        for old_name in install.RETIRED_USER_SKILLS:
            self.assertEqual(pre_data["skills"][old_name], "remove")
            self.assertTrue((legacy_skills / old_name).is_dir())
        # Local edit inside a retired directory triggers conflict instead of deleting it.
        edited = legacy_skills / "python-db-engineering/SKILL.md"
        orig_text = edited.read_text()
        edited.write_text(orig_text + "\nlocal edit\n")
        blocked = subprocess.run(
            [sys.executable, "-I", "-B", self.repo / "install.py"],
            capture_output=True,
            text=True,
            env=self.env,
        )
        self.assertNotEqual(blocked.returncode, 0)
        self.assertEqual(
            json.loads(blocked.stdout)["skills"]["python-db-engineering"], "conflict"
        )
        for old_name in install.RETIRED_USER_SKILLS:
            self.assertTrue((legacy_skills / old_name).is_dir())
        edited.write_text(orig_text)
        # Clean upgrade auto-removes unmodified retired directories and backs them up in previous/.
        upgraded = self.invoke("-I", self.repo / "install.py", split=True)
        up_data = json.loads(upgraded.stdout)
        for old_name in install.RETIRED_USER_SKILLS:
            self.assertEqual(up_data["skills"][old_name], "remove")
            self.assertFalse((legacy_skills / old_name).exists())
        backup = next(
            path
            for path in (self.home / ".agents").glob(".agent-rules-*/previous")
            if str(path) in upgraded.stderr
        )
        self.assertEqual((backup / install.STATE).read_bytes(), old_state_bytes)
        for old_name in install.RETIRED_USER_SKILLS:
            self.assertEqual(snapshot(backup / old_name), retired_before[old_name])
        new_state = json.loads((self.home / ".agents" / install.STATE).read_text())
        self.assertEqual(set(new_state), set(install.SKILLS))
        # Second dry-run shows only the 6 active skills as keep.
        again = json.loads(self.invoke("-I", self.repo / "install.py", "--dry-run"))
        self.assertEqual(again["skills"], {name: "keep" for name in install.SKILLS})
        self.assertEqual(again["record"], "keep")
        # Untracked directory sharing a retired name triggers conflict instead of silent removal.
        stray = legacy_skills / "pyinstaller-packaging"
        stray.mkdir()
        (stray / "SKILL.md").write_text("custom copy")
        untracked = subprocess.run(
            [sys.executable, "-I", "-B", self.repo / "install.py"],
            capture_output=True,
            text=True,
            env=self.env,
        )
        self.assertNotEqual(untracked.returncode, 0)
        self.assertEqual(
            json.loads(untracked.stdout)["skills"]["pyinstaller-packaging"], "conflict"
        )
        self.assertEqual((stray / "SKILL.md").read_text(), "custom copy")
        shutil.rmtree(self.home / ".agents")
        self.invoke("-I", self.repo / "install.py")
        kit = self.home / ".agents/skills" / install.WORKSPACE_SKILL
        for version, expected in (("99.0.0", "downgrade"), ("?", "unknown")):
            (kit / "assets/VERSION").write_text(version)
            before = snapshot(self.home)
            result = subprocess.run(
                [sys.executable, "-I", "-B", self.repo / "install.py", "--dry-run"],
                capture_output=True,
                text=True,
                env=self.env,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout)["version_change"], expected)
            self.assertIn("警告", result.stderr)
            self.assertEqual(snapshot(self.home), before)

    def test_explicit_project_install(self):
        project = self.root / "frontend"
        project.mkdir()
        (project / "package.json").write_text("{}")
        source = self.repo / "project-skills"
        ai, ui, fe_skill, pi_skill = install.PROJECT_SKILLS
        cmd = ["-I", self.repo / "install.py"]
        target = ["--project", project]
        for flags in [
            target,
            ["--skill", ai],
            [*target, "--skill", install.SKILLS[0]],
            [*target, "--skill", "go-project-engineering"],
            [*target, "--skill", "rust-project-engineering"],
            ["--project", self.home, "--skill", ui],
            ["--project", self.repo, "--skill", ai],
        ]:
            self.invoke(*cmd, *flags, fail=True)
        promoted_err = self.invoke(
            *cmd, *target, "--skill", "go-project-engineering", fail=True
        )
        self.assertIn("已升格为用户级 Skill", promoted_err)
        self.assertFalse((project / ".agents").exists())
        entry = [*cmd, *target, "--skill"]
        before = snapshot(project)
        self.invoke(*entry, ui, "--dry-run")
        self.assertEqual(snapshot(project), before)
        local = project / ".agents"
        dest = local / "skills"
        first = json.loads(self.invoke(*entry, ui))
        self.assertEqual(first["scope"], "project")
        self.assertEqual(first["skills"], {ui: "add"})
        self.assertEqual({p.name for p in dest.iterdir()}, {ui})
        self.assertEqual(snapshot(dest / ui), snapshot(source / ui))
        combined = [*entry, ai, "--skill", ui]
        self.assertEqual(
            json.loads(self.invoke(*combined))["skills"], {ai: "add", ui: "keep"}
        )
        state = local / install.STATE
        self.assertEqual(set(json.loads(state.read_text())), {ui, ai})
        self.assertEqual(snapshot(dest / ai), snapshot(source / ai))
        stamp = state.stat().st_mtime_ns
        self.assertEqual(json.loads(self.invoke(*entry, ai))["record"], "keep")
        self.assertEqual(stamp, state.stat().st_mtime_ns)
        updated = source / ui / "SKILL.md"
        updated.write_text(updated.read_text() + "\nRevision.\n")
        ui_before = snapshot(dest / ui)
        page = dest / ai / "SKILL.md"
        old = page.read_bytes()
        page.write_text("local customization")
        self.invoke(*combined, fail=True)
        self.assertEqual(snapshot(dest / ui), ui_before)
        self.assertEqual(page.read_text(), "local customization")
        output = self.invoke(*entry, ui, split=True)
        result = json.loads(output.stdout)
        self.assertEqual(result["skills"], {ui: "update"})
        backup = next(local.glob(".agent-rules-*/previous"))
        self.assertIn(str(backup), output.stderr)
        self.assertEqual(snapshot(backup / ui), ui_before)
        self.assertEqual(snapshot(dest / ui), snapshot(source / ui))
        self.assertEqual(page.read_text(), "local customization")
        page.write_bytes(old)
        self.assertEqual(json.loads(self.invoke(*combined))["record"], "keep")
        self.assertEqual(set(json.loads(state.read_text())), {ui, ai})
        self.assertFalse((self.home / ".agents").exists())
        self.assertEqual((project / "package.json").read_text(), "{}")
        self.assertEqual(
            set(p.name for p in project.iterdir()), {"package.json", ".agents"}
        )
        for name in (ui, ai):
            page = dest / name / "SKILL.md"
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text()):
                if "://" not in link:
                    file = (page.parent / link).resolve()
                    self.assertTrue(file.is_relative_to(page.parent) and file.is_file())
        # A second project can install pyinstaller-packaging and receives shadowing warning if user skill exists.
        other = self.root / "inference"
        other.mkdir()
        (other / "pyproject.toml").touch()
        (other / ".agents/skills" / install.SKILLS[3]).mkdir(parents=True)
        warned = self.invoke(
            *cmd, "--project", other, "--skill", ai, "--skill", pi_skill, split=True
        )
        self.assertEqual(
            json.loads(warned.stdout)["skills"], {ai: "add", pi_skill: "add"}
        )
        self.assertIn("遮蔽风险", warned.stderr)
        # Legacy Go project with promoted skill in .agents/.agent-rules.json stays compatible.
        go_repo = self.root / "go-app"
        go_repo.mkdir()
        (go_repo / "go.mod").write_text("module example.com/sample\n\ngo 1.24.0\n")
        (go_repo / ".agents/skills/go-project-engineering").mkdir(parents=True)
        (go_repo / ".agents" / install.STATE).write_text(
            json.dumps({"go-project-engineering": "0" * 64})
        )
        legacy_out = self.invoke(
            *cmd, "--project", go_repo, "--skill", fe_skill, split=True
        )
        self.assertEqual(json.loads(legacy_out.stdout)["skills"], {fe_skill: "add"})
        self.assertIn("遮蔽风险", legacy_out.stderr)
        self.assertIn("go-project-engineering", legacy_out.stderr)
        fe_page = go_repo / ".agents/skills" / fe_skill / "SKILL.md"
        for link in re.findall(r"\]\(([^)]+)\)", fe_page.read_text()):
            if "://" not in link:
                file = (fe_page.parent / link).resolve()
                self.assertTrue(file.is_relative_to(fe_page.parent) and file.is_file())

    def test_project_model_checker(self):
        root = self.root / "sample"
        module = root / "src/model"
        module.mkdir(parents=True)
        (root / "README.md").touch()
        ai = install.PROJECT_SKILLS[0]
        self.invoke("-I", self.repo / "install.py", "--project", root, "--skill", ai)
        checker = root / ".agents/skills" / ai / "scripts/validate_model_module.py"
        args = ["-I", checker, "--project-root", root, "--model-dir", "src/model"]
        (module / "registry.py").write_text("raise RuntimeError('never import')\n")
        (module / "base.py").write_text(
            "class BaseInference:\n"
            + "".join(
                f"    def {name}(self): pass\n"
                for name in (
                    "load_model",
                    "unload_model",
                    "preprocess",
                    "predict",
                    "postprocess",
                    "run",
                )
            )
        )
        (module / "factory.py").write_text(
            "assert issubclass(adapter, BaseInference)\n"
        )
        (module / "loader.py").write_text(
            "adapter.load_model()\nadapter.unload_model()\n"
        )
        adapter = module / "adapter.py"
        adapter.write_text(
            "class Adapter(BaseInference):\n    def predict(self): pass\n"
        )
        failed = subprocess.run(
            [sys.executable, *args], text=True, capture_output=True, env=self.env
        )
        self.assertEqual(failed.returncode, 1)
        self.assertIn("postprocess", failed.stdout)
        adapter.write_text(
            adapter.read_text()
            + "    def preprocess(self): pass\n    def postprocess(self): pass\n"
        )
        before = snapshot(root)
        self.invoke(*args)
        self.assertEqual(snapshot(root), before)
        # Multi-backend isolation and forbidden training imports.
        shared = module / "shared"
        shared.mkdir()
        (shared / "prep.py").write_text("import numpy as np\n")
        onnx_dir = module / "onnx"
        onnx_dir.mkdir()
        (onnx_dir / "det.py").write_text("from src.model.shared import prep\n")
        rk_dir = module / "rk3588"
        rk_dir.mkdir()
        (rk_dir / "det.py").write_text("from src.model.shared import prep\n")
        self.invoke(*args, "--forbid-imports", "torch,torchvision")
        (shared / "prep.py").write_text("import onnxruntime\n")
        bad_shared = subprocess.run(
            [sys.executable, *args], text=True, capture_output=True, env=self.env
        )
        self.assertEqual(bad_shared.returncode, 1)
        self.assertIn("shared", bad_shared.stdout)
        (shared / "prep.py").write_text("import numpy as np\n")
        (onnx_dir / "det.py").write_text("from src.model.rk3588 import det\n")
        bad_cross = subprocess.run(
            [sys.executable, *args], text=True, capture_output=True, env=self.env
        )
        self.assertEqual(bad_cross.returncode, 1)
        self.assertIn("交叉导入", bad_cross.stdout)
        (onnx_dir / "det.py").write_text("import torch\n")
        bad_torch = subprocess.run(
            [sys.executable, *args, "--forbid-imports", "torch,torchvision"],
            text=True,
            capture_output=True,
            env=self.env,
        )
        self.assertEqual(bad_torch.returncode, 1)
        self.assertIn("torch", bad_torch.stdout)

    def test_frontend_and_go_project_skills(self):
        # 1. Frontend dependency layer & cycle gate via node.
        if shutil.which("node"):
            fe = self.root / "fe"
            (fe / "package.json").parent.mkdir(parents=True, exist_ok=True)
            (fe / "package.json").write_text("{}")
            self.invoke(
                "-I",
                self.repo / "install.py",
                "--project",
                fe,
                "--skill",
                "frontend-engineering",
            )
            checker = (
                fe
                / ".agents/skills/frontend-engineering/scripts/check_dependencies.mjs"
            )
            for rel, body in {
                "src/types/item.ts": "export interface Item { id: string; }\n",
                "src/utils/fmt.ts": "import type { Item } from '../types/item';\nexport const fmt = (x: Item) => x.id;\n",
                "src/services/api.ts": "import { fmt } from '../utils/fmt';\nexport const load = () => fmt({ id: '1' });\n",
                "src/pages/Home.tsx": "import { load } from '../services/api';\nexport const Home = () => load();\n",
            }.items():
                p = fe / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body)
            ok = subprocess.run(
                ["node", str(checker), "--root", str(fe), "--src", "src"],
                text=True,
                capture_output=True,
                env=self.env,
            )
            self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
            self.assertTrue(json.loads(ok.stdout)["ok"])
            # Upward runtime import fails.
            (fe / "src/utils/fmt.ts").write_text(
                "import { load } from '../services/api';\nexport const fmt = () => load();\n"
            )
            bad = subprocess.run(
                ["node", str(checker), "--root", str(fe), "--src", "src"],
                text=True,
                capture_output=True,
                env=self.env,
            )
            self.assertEqual(bad.returncode, 1)
            report = json.loads(bad.stdout)
            self.assertTrue(report["violations"] and report["cycles"])

        # 2. User-level Go skill init_go_project.py + real go test ./... + negative check.
        if shutil.which("go"):
            self.invoke("-I", self.repo / "install.py")
            go_init = (
                self.home
                / ".agents/skills/go-project-engineering/scripts/init_go_project.py"
            )
            go_proj = self.root / "go_sample"
            self.invoke(
                "-I",
                go_init,
                "--target",
                go_proj,
                "--module",
                "example.com/notes-service",
                "--name",
                "notes",
                "--with-http",
                "--dry-run",
            )
            self.assertFalse(go_proj.exists())
            self.invoke(
                "-I",
                go_init,
                "--target",
                go_proj,
                "--module",
                "example.com/notes-service",
                "--name",
                "notes",
                "--with-http",
            )
            self.assertTrue((go_proj / ".golangci.yml").is_file())
            self.assertIn("govulncheck", (go_proj / "Makefile").read_text())
            go_env = dict(self.env, GOCACHE=str(self.root / "gocache"))
            ok_go = subprocess.run(
                ["go", "test", "./..."],
                cwd=go_proj,
                text=True,
                capture_output=True,
                env=go_env,
            )
            self.assertEqual(ok_go.returncode, 0, ok_go.stdout + ok_go.stderr)
            # Forbidden external import in domain fails TestImports.
            (go_proj / "internal/domain/model.go").write_text(
                'package domain\nimport _ "net/http"\ntype Label struct{}\n'
            )
            bad_go = subprocess.run(
                ["go", "test", "./verification/tests/architecture/..."],
                cwd=go_proj,
                text=True,
                capture_output=True,
                env=go_env,
            )
            self.assertNotEqual(bad_go.returncode, 0)
            self.assertIn("forbidden external package", bad_go.stdout)

    def test_rust_project_skill(self):
        self.invoke("-I", self.repo / "install.py")
        rs_skill_dir = self.home / ".agents/skills/rust-project-engineering"
        rs_init = rs_skill_dir / "scripts/init_rust_workspace.py"
        checker = rs_skill_dir / "scripts/check_workspace_dag.py"
        ws = self.root / "rust_ws"
        self.invoke(
            "-I",
            rs_init,
            "--target",
            ws,
            "--name",
            "workspace-cli",
            "--prefix",
            "app",
            "--dry-run",
        )
        self.assertFalse(ws.exists())
        self.invoke(
            "-I",
            rs_init,
            "--target",
            ws,
            "--name",
            "workspace-cli",
            "--prefix",
            "app",
        )
        self.assertTrue((ws / "rustfmt.toml").is_file())
        self.assertTrue((ws / "deny.toml").is_file())
        toolchain = (ws / "rust-toolchain.toml").read_text()
        self.assertIn('components = ["rustfmt", "clippy"]', toolchain)

        def run_gate(expect_ok=True):
            proc = subprocess.run(
                [sys.executable, "-I", "-B", str(checker), "--root", str(ws)],
                text=True,
                capture_output=True,
                env=self.env,
            )
            self.assertEqual(proc.returncode == 0, expect_ok, proc.stdout + proc.stderr)
            return json.loads(proc.stdout)

        self.assertTrue(run_gate(True)["ok"])

        def write_crate(name, deps, src="pub fn ok() -> i32 { 1 }\n"):
            cdir = ws / "crates" / name
            (cdir / "src").mkdir(parents=True, exist_ok=True)
            dep_lines = "".join(f'{k} = "0.1"\n' for k in deps)
            (cdir / "Cargo.toml").write_text(
                f'[package]\nname = "{name}"\nversion = "0.1.0"\n\n[dependencies]\n{dep_lines}'
            )
            (cdir / "src/lib.rs").write_text(src)

        # 1. Forbidden local crate edge (workflow -> db)
        write_crate("app-workflow", ["app-domain-core", "app-schemas", "app-db"])
        self.assertTrue(
            any("forbidden crate dependency" in e for e in run_gate(False)["errors"])
        )
        write_crate("app-workflow", ["app-domain-core", "app-schemas"])
        # 2. Crate cycle (domain -> workflow -> domain)
        write_crate("app-domain-core", ["app-schemas", "app-workflow"])
        self.assertTrue(
            any("crate dependency cycle" in e for e in run_gate(False)["errors"])
        )
        # 3. Domain pulling tokio
        write_crate("app-domain-core", ["app-schemas", "tokio"])
        self.assertTrue(
            any("transitively depends on tokio" in e for e in run_gate(False)["errors"])
        )
        write_crate("app-domain-core", ["app-schemas"])
        # 4. Single-owner driver violation (app-api -> rusqlite)
        write_crate("app-api", ["app-schemas", "app-workflow", "rusqlite"])
        self.assertTrue(
            any("restricted to ['app-db']" in e for e in run_gate(False)["errors"])
        )
        write_crate("app-api", ["app-schemas", "app-workflow"])
        # 5. Unsafe and prod unwrap outside allowed crates
        write_crate(
            "app-workflow",
            ["app-domain-core", "app-schemas"],
            "pub fn f() { unsafe {} }\n",
        )
        self.assertTrue(
            any(
                "unsafe code outside allowed crates" in e
                for e in run_gate(False)["errors"]
            )
        )
        write_crate(
            "app-workflow",
            ["app-domain-core", "app-schemas"],
            "pub fn f() { Some(1).unwrap(); }\n",
        )
        self.assertTrue(
            any(
                "unwrap/expect/panic in production" in e
                for e in run_gate(False)["errors"]
            )
        )
        write_crate("app-workflow", ["app-domain-core", "app-schemas"])
        self.assertTrue(run_gate(True)["ok"])
