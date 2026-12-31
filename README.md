# Agent Rules

简体中文 · [English](README.en.md) · [协作总手册](docs/engineering-workspace-rules.md) · [多语言指南](docs/language-guides.md) · [维护与 1.0.0 迁移](docs/maintenance-and-migration.md)

在一个仓库维护 **1.0.0 对称工程规范体系**：**6 个用户级 Skill**（3 跨语言通用底座 + Python/Go/Rust 3 个对称主力语言 Skill）、**4 个按项目选装专项**、跨语言工程基线以及 Plan/Session 协作工具。每台开发机安装一次，每个业务项目按需接入；业务源码、真实任务、凭据和验收记录保留在各自项目中。

## 一条命令安装或更新

将本仓库独立克隆到可信目录，在仓库根目录以当前开发用户运行（Linux、Python 3.11–3.13，仅用标准库）。

```bash
python3 -I -B install.py --dry-run
python3 -I -B install.py
```

安装器读取当前工作树（含未提交修改），stdout 只输出 JSON 操作计划，告警与备份路径输出到 stderr。安装后新开会话确认 6 项用户级 Skill 发现正常。避免使用 `sudo` 或把本仓放在 Skill 发现目录内。

| 返回值 | 处理方式 |
|---|---|
| `add` | 复制登记的目录到 `~/.agents/skills/` |
| `keep` | 内容一致。首次登记摘要到 `~/.agents/.agent-rules.json`，之后无变化跳过写入 |
| `update` | 仅替换与上次登记一致的副本；旧版与原记录保留在 `~/.agents/.agent-rules-*/previous/` |
| `remove` | 仅清理与上次登记一致的已退役/下沉旧目录；原件与原记录保留在 `~/.agents/.agent-rules-*/previous/` |
| `conflict` | 整批停止。先备份并比对本地改动，合并到源码或移出发现目录后重新预览 |

从旧版 `0.7.0` 升级至 `1.0.0` 时，安装器自动兼容旧 `.agent-rules.json`，将未改动的已合并或下沉旧目录移入 `~/.agents/.agent-rules-*/previous/` 备份并从 `~/.agents/skills/` 清理；若旧目录含本地修改或未登记内容则报 `conflict` 停止。详见 [1.0.0 迁移说明](docs/maintenance-and-migration.md#100-使用与迁移)。

## 按项目选择专项 Skill

以下四项按业务或交付特征显式安装到目标项目的 `.agents/skills/`（目标需已有 Git、README、AGENTS 或项目配置文件）。先预览再写入，重复运行同一命令更新所选项，不影响用户目录和 Plan。

- [ai-model-inference](project-skills/ai-model-inference/SKILL.md)：模型推理适配、多后端物理隔离、租约与设备核验（原则跨语言通用，静态脚本适用匹配 Python 布局）。
- [ui-polish-system](project-skills/ui-polish-system/SKILL.md)：页面视觉层次、交互、响应式与设计系统评审。
- [frontend-engineering](project-skills/frontend-engineering/SKILL.md)：React/TS/Vite 单向分层与零环门禁、前后端契约联动与 Playwright 分级测试。
- [pyinstaller-packaging](project-skills/pyinstaller-packaging/SKILL.md)：Linux PyInstaller 冻结打包、宿主动态库、ABI 与启动验收。

```bash
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system --dry-run
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system
python3 -I -B install.py --project /path/to/web-app --skill frontend-engineering --dry-run
python3 -I -B install.py --project /path/to/frozen-app --skill pyinstaller-packaging --dry-run
```

## 快速上手（按场景进入手册）

安装后，在**目标项目根目录**新开 Codex 会话，按需复制 ≤100 字一句话触发指令：

| 场景 | 推荐入口 |
|---|---|
| [一句式触发指令速查](docs/engineering-workspace-rules.md#一句式触发指令速查) | 14 个高频场景的 ≤100 字一句话指令（四要素公式 + 高风险两段式确认） |
| [Python 新建与存量对齐](docs/language-guides.md#python-项目) | `$python-project-engineering` 支持 `init`（生成 `Makefile` 与 `mypy`/`pyright` 基线）、只读 `audit`、`plan`/`apply`、`db` 与 `develop` |
| [Go 后端初始化与门禁](docs/language-guides.md#go-项目) | `$go-project-engineering` 支持空仓 `init`（四单文件、`dag_test.go`、`.golangci.yml` 与 `Makefile`）及只读 `audit` |
| [Rust Workspace 初始化与门禁](docs/language-guides.md#rust-项目) | `$rust-project-engineering` 支持 6-Crate `init`（含 `rust-toolchain.toml`、`check_workspace_dag.py`、`Makefile`）及只读 `audit` |
| [前端与项目专项](docs/language-guides.md#前端与项目专项) | `frontend-engineering`（`check_dependencies.mjs` + Playwright）、`ai-model-inference`、`ui-polish-system`、`pyinstaller-packaging` |
| [仅接入 Plan / 升级维护](docs/maintenance-and-migration.md#仅接入本地工程协作) | `$engineering-workspace` 仅补 `plan/`、升级 `0.7.0 → 1.0.0`、离线导出与私有备份恢复 |

### 多语言空仓初始化与只接入 Plan（命令行速查）

直接运行脚本保持非交互；每次写入前先 `--dry-run` 预览。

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

在已有仓库仅接入本地 Plan/Session 工作区（纯 `go.mod`/`Cargo.toml` 仓默认自动选用 `--profile general`）：

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD"
# Go / Rust / frontend / polyglot repos (optional explicit profile):
# python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --profile general --dry-run
python3 -I -B plan/tools/workspace.py check
python3 -I -B plan/tools/session.py list
```

当前工作区模板版本 [1.0.0](skills/engineering-workspace/assets/VERSION)（支持从 `0.7.0` 单跳升级）。存量 Python 项目只读盘点：`python3 -I -B "$HOME/.agents/skills/python-project-engineering/scripts/audit.py" --target "$PWD"`。

## 只维护一个来源（3 通用底座 + 3 主力语言）

| 源码 | 职责 |
|---|---|
| [engineering-workspace](skills/engineering-workspace/SKILL.md) | 跨语言唯一[通用基线](skills/engineering-workspace/references/)（分层/代码设计/数据库/契约/资源/可观测性/安全/验证）、[Plan 工具](skills/engineering-workspace/assets/workspace/plan/)与[工作区迁移](skills/engineering-workspace/scripts/init_workspace.py) |
| [karpathy-guidelines](skills/karpathy-guidelines/SKILL.md) | 通用编码自律与最小变更评审 |
| [project-doc-creator](skills/project-doc-creator/SKILL.md) | 通用工程文档、运维手册与 ADR |
| [python-project-engineering](skills/python-project-engineering/SKILL.md) | Python 对称单 Skill（`init`/`audit`/`plan`/`apply`/`db`/`develop`）、[规范](skills/python-project-engineering/references/)、[模板与 DB 样例](skills/python-project-engineering/assets/)与 `inspect_project.py` |
| [go-project-engineering](skills/go-project-engineering/SKILL.md) | Go 对称单 Skill（`init`/`audit`/`develop`）、`init_go_project.py`、`dag_test.go` 与存储适配 |
| [rust-project-engineering](skills/rust-project-engineering/SKILL.md) | Rust 对称单 Skill（`init`/`audit`/`develop`）、`init_rust_workspace.py`、`check_workspace_dag.py` 与 `unsafe` 隔离 |

## 收录边界与维护验收

- [distribution.txt](distribution.txt) 精确列出允许分发的 151 个通用路径；新增或移动文件先审查再登记，严禁收录真实业务源码、历史收据、模型、凭据或生产配置。[订单夹具](skills/python-project-engineering/tests/fixtures/orders/)仅供隔离三轮回归测试。
- 提交前在规则仓库根目录执行全量主测试，并按变更范围运行对应 Skill 专项测试（详见[规则仓发布核对](docs/maintenance-and-migration.md#规则仓库维护与发布前核对)与 [AGENTS.md](AGENTS.md)）：

```bash
python3 -I -B -m unittest discover -s tests -v
```

**跨语言唯一基线直达**：[分层总览](skills/engineering-workspace/references/architecture.md) · [通用代码设计](skills/engineering-workspace/references/code-design.md) · [通用数据库设计](skills/engineering-workspace/references/database-design.md) · [资源生命周期](skills/engineering-workspace/references/resource-lifecycle.md) · [契约与迁移](skills/engineering-workspace/references/contracts-and-migrations.md) · [可观测性](skills/engineering-workspace/references/observability.md) · [安全基线](skills/engineering-workspace/references/security-baseline.md) · [定向验证](skills/engineering-workspace/references/verification.md) · [工作区维护](skills/engineering-workspace/references/workspace.md)
