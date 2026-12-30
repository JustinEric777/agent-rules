# Agent Rules

[简体中文](README.md) · English · [Engineering workspace guide (Chinese)](docs/engineering-workspace-rules.md)

Maintain six user skills, two optional project skills, Python conventions, scaffolding, planning and session tools in one repository. Install once per machine and opt in per project. Each application keeps its own code, private skills, tasks and verification records.

## Install or update with one command

Clone this repository into a separate trusted directory. From its root, run the command as your development user on Linux with Python 3.11–3.13. Installation uses only the standard library.

```bash
python3 -I -B install.py
```

Preview changes with `python3 -I -B install.py --dry-run`. The installer reads the working tree, including uncommitted changes. Open a fresh session to check skill discovery. Avoid sudo and keep this checkout outside skill discovery directories.

| Result | What happens |
|---|---|
| `add` | Copies a listed directory into `~/.agents/skills/` |
| `keep` | Identical content. The first run records fingerprints in `~/.agents/.agent-rules.json`. Later unchanged runs skip writes |
| `update` | Replaces a copy only if it matches the previous record. Find the old directory and record under the reported `~/.agents/.agent-rules-*/previous/` |
| `conflict` | Stops the batch. Back up and compare local edits, merge intended changes into the source or move the custom copy outside discovery, then preview again |

The installer locks updates, switches directories individually and rolls back handled failures. Check the source version before installing because downgrades are possible. After an interruption, pause concurrent writes, inspect new, previous, the installation and its record, restore matching directories and metadata, then preview again. Unrelated skills, projects and trust settings stay untouched.

## Optional project skills

The default install updates six user skills only. Select either or both of these project skills for the target’s `.agents/skills/`. Replace the path with a real project root. For a single skill keep just one `--skill NAME` pair. Review the preview before writing.

- [ai-model-inference](project-skills/ai-model-inference/SKILL.md) covers inference adapters, registration, caching and resource ownership. Use its static checker only with compatible layouts.
- [ui-polish-system](project-skills/ui-polish-system/SKILL.md) reviews page layout, interaction, responsive behavior and design systems against the existing brand and components.

```bash
python3 -I -B install.py --project /path/to/project --skill ai-model-inference --skill ui-polish-system --dry-run
python3 -I -B install.py --project /path/to/project --skill ai-model-inference --skill ui-polish-system
```

Choose a project with Git, README.md, AGENTS.md, pyproject.toml or package.json. Repeat the same command to update selected skills. Each project keeps its own fingerprints in `.agents/.agent-rules.json`. Unselected skills stay untouched. Back up and review customized copies first. A conflict stops the batch. Check the project’s Git ignore policy separately. This operation leaves user skills and Plan setup untouched.

## Use in an application

- **Empty repository** — Ask Codex to use `$python-project-scaffold` to preview and initialize a Python project and workspace around the first real use case.
- **Existing application** — Start with a read-only `$python-project-alignment audit`. Use plan and apply for one flow at a time, preserving interfaces, data and assertions.
- **Planning tools only** — Run the following from a project with README.md, AGENTS.md or pyproject.toml. Review the preview before writing.

```bash
S="$HOME/.agents/skills/python-project-scaffold"
python3 -I -B "$S/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -I -B "$S/scripts/init_workspace.py" --target "$PWD"
python3 -I -B plan/tools/workspace.py check
python3 -I -B plan/tools/session.py list
```

For an existing workspace, start with `python3 -I -B plan/tools/workspace.py status`. To upgrade, preview with `python3 -I -B plan/tools/workspace.py upgrade --dry-run`, then remove the preview flag after review. Installing skills and upgrading a project are separate actions. Current workspace template [0.5.0](skills/python-project-scaffold/assets/VERSION). [Upgrade, repair, export and recovery](skills/python-project-scaffold/references/workspace.md) · [Explicit session handoff](skills/python-project-scaffold/assets/workspace/plan/docs/engineering.md)

## Source of truth

| Source | Responsibility |
|---|---|
| [python-project-scaffold](skills/python-project-scaffold/SKILL.md) | [Standards](skills/python-project-scaffold/references/), [project templates](skills/python-project-scaffold/assets/project/), [Plan tools and tests](skills/python-project-scaffold/assets/workspace/plan/), [setup and migration](skills/python-project-scaffold/scripts/init_workspace.py) |
| [python-project-alignment](skills/python-project-alignment/SKILL.md) | Audits and incremental migrations with the matching sibling scaffold |
| [python-db-engineering](skills/python-db-engineering/SKILL.md) | Owns SQLite and PostgreSQL assets used by scaffold when selected |
| [karpathy-guidelines](skills/karpathy-guidelines/SKILL.md) | Implementation and review |
| [project-doc-creator](skills/project-doc-creator/SKILL.md) | Engineering documentation |
| [pyinstaller-packaging](skills/pyinstaller-packaging/SKILL.md) | Packaging, host dependencies and runtime checks |

Edit shared rules here. Tools update installed copies and managed project files. Synthetic order fixtures support focused tests. Generated projects include a replaceable example. Keep application data, historical receipts, models, credentials, production settings and application-specific verification tools out of this repository.

## Distribution boundaries

[distribution.txt](distribution.txt) lists approved relative paths. Review additions before listing them. Git ignores do not replace disk checks. Before committing, run the tests below and review actual changes, untracked files and third-party terms. Automated checks can only flag known patterns.

[Order fixtures](skills/python-project-scaffold/tests/fixtures/orders/) ship with the skill for three rounds of regression testing. Ordinary projects receive a replaceable label example and the selected database assets. Plan-only setup writes workspace files only. Keep application code, configuration, history and evidence in each application.

## Maintenance and verification

The preview reports source and installed template versions plus per-skill content status. Review possible downgrades and unknown versions. Content can change within a version. Tests compare Git with disk and skip checkout metadata checks offline. The installer checks skill distribution independently of Git.

```bash
python3 -I -B -m unittest discover -s tests -v
```

Tests use a temporary HOME for installs, repeat runs, updates, conflicts, locking, rollback and detached workspaces. Optional pytest discovery defaults to the root tests directory. Select focused [scaffold tests](skills/python-project-scaffold/SKILL.md) when changing templates. Review the file list, sensitive content and third-party terms before committing. Include versioning, migration and rollback for managed changes. See [AGENTS.md](AGENTS.md).
