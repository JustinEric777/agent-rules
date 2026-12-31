# Agent Rules

[简体中文](README.md) · English · [Engineering workspace guide (Chinese)](docs/engineering-workspace-rules.md)

Maintain nine user skills, three optional project skills, Python/Go/Rust/frontend conventions, project scaffolding, and cross-language planning and session tools in one repository. Install once per machine and opt in per project. Each application keeps its own code, private skills, tasks and verification records.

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

The default install updates nine user skills (including the cross-language `engineering-workspace` and the Python, Go and Rust language skills). Select any of these three domain/frontend project skills for the target’s `.agents/skills/`. Replace the path with a real project root. For a single skill keep just one `--skill NAME` pair. Review the preview before writing.

- [ai-model-inference](project-skills/ai-model-inference/SKILL.md) covers inference adapters, multi-backend isolation, registration, caching and resource ownership. Use its static checker only with compatible layouts.
- [ui-polish-system](project-skills/ui-polish-system/SKILL.md) reviews page layout, interaction, responsive behavior and design systems against the existing brand and components.
- [frontend-engineering](project-skills/frontend-engineering/SKILL.md) covers React/TS/Vite unidirectional layer and cycle gates, backend-frontend contract sync and tiered Playwright testing.

```bash
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system --dry-run
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system
python3 -I -B install.py --project /path/to/web-app --skill frontend-engineering --dry-run
```

Choose a project with Git, README.md, AGENTS.md, pyproject.toml, package.json, go.mod, Cargo.toml or Makefile. Repeat the same command to update selected skills. Each project keeps its own fingerprints in `.agents/.agent-rules.json`. Unselected skills stay untouched. Back up and review customized copies first. A conflict stops the batch. Check the project’s Git ignore policy separately. This operation leaves user skills and Plan setup untouched.

## Use in an application

After installation, start a fresh Codex session in the **target project root**. The guide links below open copyable prompts in Chinese. Replace the example use case with your own.

| Task | How to start |
|---|---|
| [One-sentence trigger prompts](docs/engineering-workspace-rules.md#一句式触发指令速查) | 14 ready-to-use short prompts (≤100 chars) covering scaffolding, alignment, daily work and multi-stack checks |
| [Create a Python project](docs/engineering-workspace-rules.md#新建-python-项目) | Use `$python-project-scaffold` to confirm the model and reasoning effort, then build the project and workspace around one real use case |
| [Align an existing project](docs/engineering-workspace-rules.md#存量项目单次会话对齐) | Use `$python-project-alignment` to audit first and migrate one authorized flow at a time. Preserve public commands, imports and deployment contracts |
| [Add a command or feature](docs/engineering-workspace-rules.md#日常新增命令或业务能力) | Describe the behavior and acceptance criteria. Reuse existing entry points, domain rules and write paths |
| [Go, Rust & frontend setup](docs/engineering-workspace-rules.md#多语言与前端项目使用示例) | Use user-level `$go-project-engineering` / `$rust-project-engineering` (with built-in `init`) or opt-in frontend skill plus `$engineering-workspace` |
| [Adopt updated rules](docs/engineering-workspace-rules.md#同步最新规则到已有项目) | Check the user installation, workspace and root instructions separately. Decide on source migration independently |

- **Planning tools only** — Run the following from a project with README.md, AGENTS.md, pyproject.toml, go.mod, Cargo.toml, package.json or Makefile (add `--profile general` for Go/Rust/frontend/non-Python repos to omit the Python dependency checker; pure `go.mod`/`Cargo.toml` repos select `general` automatically). Review the preview before writing.

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD"
# Go / Rust / frontend / polyglot repos (optional explicit profile):
# python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --profile general --dry-run
python3 -I -B plan/tools/workspace.py check
python3 -I -B plan/tools/session.py list
```

For an existing workspace, start with `python3 -I -B plan/tools/workspace.py status`. To upgrade, preview with `python3 -I -B plan/tools/workspace.py upgrade --dry-run`, then remove the preview flag after review. Installing skills and upgrading a project are separate actions. Current workspace template [0.8.0](skills/engineering-workspace/assets/VERSION). [Upgrade, repair, export and recovery](skills/engineering-workspace/references/workspace.md) · [Explicit session handoff](skills/engineering-workspace/assets/workspace/plan/docs/engineering.md)

## Python entry points

For new projects, the scaffold agent asks which Codex model and reasoning effort to use before writing files. You can inherit your user settings. See the [new project guide](docs/engineering-workspace-rules.md#新建-python-项目). The scripts remain non-interactive.

Choose the [entry points](skills/python-project-scaffold/references/entrypoints.md) in an empty project root. This example creates a FastAPI-only service. Review the preview before running the second Python command.

```bash
S="$HOME/.agents/skills/python-project-scaffold"
python3 -B "$S/scripts/init_project.py" --target "$PWD" --name sample --python 3.12 --features workflow,fastapi --dry-run
python3 -B "$S/scripts/init_project.py" --target "$PWD" --name sample --python 3.12 --features workflow,fastapi
```

When wiring is needed, use one `bootstrap.py` at the source root. Keep the CLI in `cli/cli.py` and extract helpers only for independent responsibilities. The default cli,workflow uses `python -m cli.cli`. Select workflow,api for WSGI `api.router:application` or workflow,fastapi for ASGI `api.app:app`. Add cli to share one workflow across both protocols. Only add server to FastAPI when running `python -m api.server` in the foreground. Preserve external hosting and existing management commands. From an existing project root run `python3 -I -B "$HOME/.agents/skills/python-project-alignment/scripts/audit.py" --target "$PWD"` for a read-only inventory before migrating one use case at a time.

install.py writes a single JSON plan to stdout and diagnostics and backup notices to stderr. Early errors may leave stdout empty. Confirm success via exit status, installed digests and a second preview.

## Source of truth

| Source | Responsibility |
|---|---|
| [engineering-workspace](skills/engineering-workspace/SKILL.md) | Cross-language [standards](skills/engineering-workspace/references/), [Plan tools and tests](skills/engineering-workspace/assets/workspace/plan/), [workspace setup and migration](skills/engineering-workspace/scripts/init_workspace.py) |
| [python-project-scaffold](skills/python-project-scaffold/SKILL.md) | Python [standards](skills/python-project-scaffold/references/), [project templates](skills/python-project-scaffold/assets/project/) and `inspect_project.py` |
| [python-project-alignment](skills/python-project-alignment/SKILL.md) | Audits and incremental migrations with the matching sibling scaffold and workspace |
| [python-db-engineering](skills/python-db-engineering/SKILL.md) | Owns SQLite and PostgreSQL assets used by scaffold when selected |
| [go-project-engineering](skills/go-project-engineering/SKILL.md) | Go scaffold `init_go_project.py`, single-file assembly, dual DAG gate and DB norms |
| [rust-project-engineering](skills/rust-project-engineering/SKILL.md) | Rust Workspace scaffold `init_rust_workspace.py`, offline crate DAG gate and unsafe isolation |
| [karpathy-guidelines](skills/karpathy-guidelines/SKILL.md) | Implementation and review |
| [project-doc-creator](skills/project-doc-creator/SKILL.md) | Engineering documentation and ADRs |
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

[Before delivery](docs/engineering-workspace-rules.md#交付前核对), reconcile behavior, evidence and documentation. Split work when acceptance or rollback is independent. Agents maintain tasks and checkpoints by delivery goal, even without an explicit planning request. Resume explicitly. Analysis alone makes no changes. Preview direct upgrades only from 0.7.0 to 0.8.0 on a private copy (existing 0.7.0 `workspace.py` upgrades smoothly via the thin bridge in scaffold). For 0.6.0 or earlier, verify a historical kit using the [support window](skills/engineering-workspace/references/workspace.md). Check managed digests, capabilities and local edits. Map actual imports before enabling entrypoint restrictions.

[Resource lifecycle](skills/engineering-workspace/references/resource-lifecycle.md) · [Contracts and migrations](skills/engineering-workspace/references/contracts-and-migrations.md) · [Verification](skills/engineering-workspace/references/verification.md) · [Observability](skills/engineering-workspace/references/observability.md) · [Security baseline](skills/engineering-workspace/references/security-baseline.md)
