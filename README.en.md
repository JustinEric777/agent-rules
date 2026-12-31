# Agent Rules

[简体中文](README.md) · English · [Workspace Guide (ZH)](docs/engineering-workspace-rules.md) · [Language Guides (ZH)](docs/language-guides.md) · [Maintenance & 1.0.0 Migration (ZH)](docs/maintenance-and-migration.md)

Maintain the **1.0.0 symmetric engineering system** in one repository: **six user skills** (three cross-language foundations + three symmetric language skills for Python, Go and Rust), **four optional project skills**, single-source cross-language baselines, and local Plan/Session tools. Install once per machine and opt in per project; each application keeps its own code, real tasks, credentials and verification records.

## Install or update with one command

Clone this repository into a separate trusted directory and run as your development user from the repo root (Linux, Python 3.11–3.13, standard library only).

```bash
python3 -I -B install.py --dry-run
python3 -I -B install.py
```

The installer reads the current working tree (including uncommitted edits), writes a single JSON action plan to stdout, and sends warnings and backup paths to stderr. Open a fresh session to confirm all six user skills are discovered. Avoid `sudo` and keep this checkout outside skill discovery directories.

| Result | What happens |
|---|---|
| `add` | Copies a listed directory into `~/.agents/skills/` |
| `keep` | Identical content. First run records digests in `~/.agents/.agent-rules.json`; later unchanged runs skip writes |
| `update` | Replaces a copy only if it matches the previous record; old copies and state stay in `~/.agents/.agent-rules-*/previous/` |
| `remove` | Removes a retired or demoted directory only if it matches the previous record; old copies and state stay in `~/.agents/.agent-rules-*/previous/` |
| `conflict` | Stops the batch. Back up and compare local edits, merge intended changes or move custom copies outside discovery, then preview again |

Upgrading from `0.7.0` to `1.0.0` stays compatible with legacy `.agent-rules.json` records, automatically moves unmodified retired or demoted directories into `~/.agents/.agent-rules-*/previous/` and removes them from `~/.agents/skills/`; locally edited or untracked directories trigger `conflict` instead of deletion. See [1.0.0 migration](docs/maintenance-and-migration.md#100-使用与迁移).

## Optional project skills

Select any of these four domain or delivery skills for a target project’s `.agents/skills/` (requires Git, README, AGENTS or a project manifest). Preview before writing; repeat the command to update selected items without touching user skills or Plan setup.

- [ai-model-inference](project-skills/ai-model-inference/SKILL.md): inference adapters, multi-backend isolation, resource leases and device checks (language-agnostic rules; static checker targets compatible Python layouts).
- [ui-polish-system](project-skills/ui-polish-system/SKILL.md): page-level visual hierarchy, interaction, responsive layout and design-system review.
- [frontend-engineering](project-skills/frontend-engineering/SKILL.md): React/TS/Vite unidirectional layer and cycle gates, backend-frontend contract sync and tiered Playwright regression.
- [pyinstaller-packaging](project-skills/pyinstaller-packaging/SKILL.md): Linux PyInstaller freezing, bundled shared libraries, host ABI requirements and startup checks.

```bash
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system --dry-run
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system
python3 -I -B install.py --project /path/to/web-app --skill frontend-engineering --dry-run
python3 -I -B install.py --project /path/to/frozen-app --skill pyinstaller-packaging --dry-run
```

## Quick start (by task)

After installation, start a fresh Codex session in the **target project root** and use a ≤100-char one-sentence trigger prompt:

| Task | Where to start |
|---|---|
| [One-sentence trigger prompts](docs/engineering-workspace-rules.md#一句式触发指令速查) | 14 ready-to-use short prompts (≤100 chars, four-part formula + two-step confirmation for risky writes) |
| [Python scaffolding & alignment](docs/language-guides.md#python-项目) | `$python-project-engineering` with `init` (`Makefile` + `mypy`/`pyright` baseline), read-only `audit`, `plan`/`apply`, `db` and `develop` |
| [Go scaffolding & DAG gates](docs/language-guides.md#go-项目) | `$go-project-engineering` with `init` (four single-file entries, `dag_test.go`, `.golangci.yml`, `Makefile`) and read-only `audit` |
| [Rust workspace & DAG gates](docs/language-guides.md#rust-项目) | `$rust-project-engineering` with 6-crate `init` (`rust-toolchain.toml`, `check_workspace_dag.py`, `Makefile`) and read-only `audit` |
| [Frontend & optional skills](docs/language-guides.md#前端与项目专项) | `frontend-engineering` (`check_dependencies.mjs` + Playwright), `ai-model-inference`, `ui-polish-system`, `pyinstaller-packaging` |
| [Plan-only setup & upgrades](docs/maintenance-and-migration.md#仅接入本地工程协作) | `$engineering-workspace` for Plan-only setup, `0.7.0 → 1.0.0` single-hop upgrade, offline export and backup restore |

### Multi-language scaffolding & Plan-only setup (CLI reference)

Scripts run non-interactively; always review `--dry-run` before removing the preview flag.

```bash
# Python empty repo (FastAPI example; generates Makefile + mypy/pyright baseline)
P="$HOME/.agents/skills/python-project-engineering"
python3 -B "$P/scripts/init_project.py" --target "$PWD" --name sample --python 3.12 --features workflow,fastapi --dry-run

# Go empty repo (4 single-file entries + dag_test.go + .golangci.yml + Makefile)
G="$HOME/.agents/skills/go-project-engineering"
python3 -I -B "$G/scripts/init_go_project.py" --target "$PWD" --module example.com/notes-service --name notes --dry-run

# Rust empty repo (6-crate Workspace + rust-toolchain.toml + check_workspace_dag.py + Makefile)
R="$HOME/.agents/skills/rust-project-engineering"
python3 -I -B "$R/scripts/init_rust_workspace.py" --target "$PWD" --name workspace-cli --prefix app --dry-run
```

Add only the local Plan/Session workspace to an existing repository (pure `go.mod`/`Cargo.toml` repos select `--profile general` automatically):

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD"
# Go / Rust / frontend / polyglot repos (optional explicit profile):
# python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --profile general --dry-run
python3 -I -B plan/tools/workspace.py check
python3 -I -B plan/tools/session.py list
```

Current workspace template [1.0.0](skills/engineering-workspace/assets/VERSION) (direct single-hop upgrade from `0.7.0`). Read-only Python repo inventory: `python3 -I -B "$HOME/.agents/skills/python-project-engineering/scripts/audit.py" --target "$PWD"`.

## Source of truth (3 foundations + 3 language skills)

| Source | Responsibility |
|---|---|
| [engineering-workspace](skills/engineering-workspace/SKILL.md) | Single cross-language source of truth for [baselines](skills/engineering-workspace/references/) (architecture, code design, database design, contracts, lifecycle, observability, security, verification), [Plan tools](skills/engineering-workspace/assets/workspace/plan/) and [workspace lifecycle](skills/engineering-workspace/scripts/init_workspace.py) |
| [karpathy-guidelines](skills/karpathy-guidelines/SKILL.md) | Implementation discipline and minimal-change review |
| [project-doc-creator](skills/project-doc-creator/SKILL.md) | Engineering documentation, runbooks and ADRs |
| [python-project-engineering](skills/python-project-engineering/SKILL.md) | Symmetric Python skill (`init`/`audit`/`plan`/`apply`/`db`/`develop`), [standards](skills/python-project-engineering/references/), [templates & DB assets](skills/python-project-engineering/assets/) and `inspect_project.py` |
| [go-project-engineering](skills/go-project-engineering/SKILL.md) | Symmetric Go skill (`init`/`audit`/`develop`), `init_go_project.py`, `dag_test.go` and DB adapter |
| [rust-project-engineering](skills/rust-project-engineering/SKILL.md) | Symmetric Rust skill (`init`/`audit`/`develop`), `init_rust_workspace.py`, `check_workspace_dag.py` and `unsafe` isolation |

## Distribution boundaries & verification

- [distribution.txt](distribution.txt) lists all 151 approved relative paths; review additions before listing them and keep real application code, receipts, models, credentials and production configs out of this repo. [Order fixtures](skills/python-project-engineering/tests/fixtures/orders/) support isolated three-round regression tests only.
- Run the full repository test suite before committing and run skill-specific suites for affected templates (see [release checklist](docs/maintenance-and-migration.md#规则仓库维护与发布前核对) and [AGENTS.md](AGENTS.md)):

```bash
python3 -I -B -m unittest discover -s tests -v
```

**Cross-language baselines**: [Architecture overview](skills/engineering-workspace/references/architecture.md) · [Code design](skills/engineering-workspace/references/code-design.md) · [Database design](skills/engineering-workspace/references/database-design.md) · [Resource lifecycle](skills/engineering-workspace/references/resource-lifecycle.md) · [Contracts & migrations](skills/engineering-workspace/references/contracts-and-migrations.md) · [Observability](skills/engineering-workspace/references/observability.md) · [Security baseline](skills/engineering-workspace/references/security-baseline.md) · [Verification](skills/engineering-workspace/references/verification.md) · [Workspace lifecycle](skills/engineering-workspace/references/workspace.md)
