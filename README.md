# Agent Rules

简体中文 · [English](README.en.md) · [工程协作手册](docs/engineering-workspace-rules.md)

在一个仓库维护 9 个用户级 Skill、3 个可选项目级 Skill、Python/Go/Rust/前端工程规范、项目骨架、跨语言 Plan 与 Session 工具。每台机器安装一次，每个项目按需接入。业务源码、项目专用 Skill、真实任务和验证记录保留在各自的项目中。

## 一条命令安装或更新

将本仓库独立克隆到可信目录，在仓库根目录以当前开发用户运行。适用于 Linux、Python 3.11–3.13，安装只需标准库。

```bash
python3 -I -B install.py
```

可先用 `python3 -I -B install.py --dry-run` 核对差异。安装器读取当前工作树，包括未提交修改。安装后新开会话确认 Skill 来源。避免以 sudo 运行或把仓库放在 Skill 发现目录中。

| 返回值 | 处理方式 |
|---|---|
| `add` | 复制登记的目录到 `~/.agents/skills/` |
| `keep` | 内容一致。首次登记摘要到 `~/.agents/.agent-rules.json`，之后无变化则跳过写入 |
| `update` | 仅替换与上次登记一致的副本。旧版和登记记录保存在输出的 `~/.agents/.agent-rules-*/previous/` |
| `conflict` | 整批停止。先备份并比对本地改动，合并到源码或将定制目录移出发现范围，重新预览 |

安装器有互斥与失败回退，按目录切换。预览会提示可能的降级。写入前请确认来源版本，安装器允许回退。中断后先停止并行写入，核对 new、previous、用户目录和记录，恢复匹配的目录与登记记录，再预览。保留其他 Skill、项目和授权配置。

## 按项目选择专项 Skill

默认安装更新九个用户级 Skill（含跨语言 `engineering-workspace` 以及 Python / Go / Rust 主力语言 Skill）。以下三项按业务特征独立选装，安装到目标项目的 `.agents/skills/`。项目路径替换为实际根目录，单装时只保留所需的一组 `--skill 名称`。先预览再写入。

- [ai-model-inference](project-skills/ai-model-inference/SKILL.md) 适合模型推理适配、多后端隔离、注册、缓存和资源生命周期。静态检查器仅适用于匹配的工程布局。
- [ui-polish-system](project-skills/ui-polish-system/SKILL.md) 适合页面级视觉、交互、响应式和设计系统评审，复用现有品牌与组件。
- [frontend-engineering](project-skills/frontend-engineering/SKILL.md) 适合 React/TS/Vite 前端单向分层与零环门禁、前后端契约联动及 Playwright 分级测试。

```bash
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system --dry-run
python3 -I -B install.py --project /path/to/python-app --skill ai-model-inference --skill ui-polish-system
python3 -I -B install.py --project /path/to/web-app --skill frontend-engineering --dry-run
```

项目需要已有 Git、README.md、AGENTS.md、pyproject.toml、package.json、go.mod、Cargo.toml 或 Makefile。安装位置由 `--project` 明确指定，重复执行同一命令更新所选项。项目独立记录摘要到 `.agents/.agent-rules.json`。未选择的 Skill 保持原样。已有同名定制先备份、比对并迁移项目差异，冲突时整批停止。按项目自行检查 Git 忽略策略。该操作不写用户目录或接入 Plan。

## 在业务项目中使用

安装后，在**目标项目根目录**新开 Codex 会话。按场景打开手册，复制对应指令并替换业务示例。

| 场景 | 使用方式 |
|---|---|
| [一句式触发指令速查](docs/engineering-workspace-rules.md#一句式触发指令速查) | 14 个高频场景的 ≤100 字一句话触发指令，覆盖新建、对齐、日常开发与多语言评审 |
| [新建 Python 项目](docs/engineering-workspace-rules.md#新建-python-项目) | 用 `$python-project-scaffold` 确认模型与推理强度，按第一条业务链生成项目和工作区 |
| [对齐已有项目](docs/engineering-workspace-rules.md#存量项目单次会话对齐) | 用 `$python-project-alignment` 先审计，再按授权逐链迁移。保留已有公开命令、导入和部署契约 |
| [日常新增需求](docs/engineering-workspace-rules.md#日常新增命令或业务能力) | 直接描述业务行为和验收条件。沿用现有入口、领域规则和写入路径 |
| [Go / Rust / 前端项目](docs/engineering-workspace-rules.md#多语言与前端项目使用示例) | 直接用用户级 `$go-project-engineering` / `$rust-project-engineering`（含一键 `init`）或项目选装前端 Skill，配合 `$engineering-workspace` 接入 |
| [同步最新规则](docs/engineering-workspace-rules.md#同步最新规则到已有项目) | 分别核对用户安装、项目工作区和根规则。源码迁移单独决定 |

- **只接入 Plan**　在已有 README.md、AGENTS.md、pyproject.toml、go.mod、Cargo.toml、package.json 或 Makefile 的项目根目录执行以下命令（Go/Rust/前端/多语言项目可加 `--profile general` 省略 Python 依赖检查器，纯 `go.mod`/`Cargo.toml` 仓默认自动选用 `general`）。预览通过后再写入。

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD"
# Go / Rust / frontend / polyglot repos (optional explicit profile):
# python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --profile general --dry-run
python3 -I -B plan/tools/workspace.py check
python3 -I -B plan/tools/session.py list
```

已有工作区先看 `python3 -I -B plan/tools/workspace.py status`。仅在要升级时运行 `python3 -I -B plan/tools/workspace.py upgrade --dry-run`，核对后去掉预览参数。安装 Skill 和升级项目是两个独立操作。当前工作区模板为 [0.8.0](skills/engineering-workspace/assets/VERSION)。[版本迁移、补缺、导出和恢复](skills/engineering-workspace/references/workspace.md) · [显式续接](skills/engineering-workspace/assets/workspace/plan/docs/engineering.md)

## 新建 Python 执行入口

用 scaffold 创建新项目时，Agent 会先确认 Codex 模型与推理强度，可选择继承用户设置。详见[新项目说明](docs/engineering-workspace-rules.md#新建-python-项目)。直接运行脚本保持非交互。

在空项目根目录按[执行入口](skills/python-project-scaffold/references/entrypoints.md)选择组合。下面是纯 FastAPI 示例。先核对预览，再执行第二条 Python 命令。

```bash
S="$HOME/.agents/skills/python-project-scaffold"
python3 -B "$S/scripts/init_project.py" --target "$PWD" --name sample --python 3.12 --features workflow,fastapi --dry-run
python3 -B "$S/scripts/init_project.py" --target "$PWD" --name sample --python 3.12 --features workflow,fastapi
```

需要装配时只建源码根的 `bootstrap.py`。命令集中在 `cli/cli.py`，按职责最少拆分。默认 cli,workflow 用 `python -m cli.cli`。workflow,api 提供 WSGI 的 `api.router:application`。workflow,fastapi 提供 ASGI 的 `api.app:app`。双入口追加 cli，共用 workflow。仅 FastAPI 自行前台启动时追加 server 并用 `python -m api.server`。外部托管或管理型 CLI 保留原调用方式。在存量项目根运行 `python3 -I -B "$HOME/.agents/skills/python-project-alignment/scripts/audit.py" --target "$PWD"` 只读审计，逐链对齐。

install.py 的 stdout 只输出 JSON 操作计划，警告与备份提示到 stderr。前置错误可无输出。以退出码、目标摘要和再次预览确认完成。

## 只维护一个来源

| 源码 | 职责 |
|---|---|
| [engineering-workspace](skills/engineering-workspace/SKILL.md) | 跨语言 [通用基线](skills/engineering-workspace/references/)、[Plan 脚本与测试](skills/engineering-workspace/assets/workspace/plan/)、[工作区初始化与迁移](skills/engineering-workspace/scripts/init_workspace.py) |
| [python-project-scaffold](skills/python-project-scaffold/SKILL.md) | Python [规范](skills/python-project-scaffold/references/)、[工程模板](skills/python-project-scaffold/assets/project/)与依赖检查器 `inspect_project.py` |
| [python-project-alignment](skills/python-project-alignment/SKILL.md) | 存量审计与渐进迁移，复用相邻同版 scaffold 与 workspace |
| [python-db-engineering](skills/python-db-engineering/SKILL.md) | 独立维护 SQLite、PostgreSQL 资产，生成数据库模块时供 scaffold 使用 |
| [go-project-engineering](skills/go-project-engineering/SKILL.md) | Go 空仓初始化 `init_go_project.py`、四单文件入口、双级 DAG 门禁与存储规范 |
| [rust-project-engineering](skills/rust-project-engineering/SKILL.md) | Rust Workspace 初始化 `init_rust_workspace.py`、离线 Crate DAG 门禁与 unsafe 隔离 |
| [karpathy-guidelines](skills/karpathy-guidelines/SKILL.md) | 编码与评审 |
| [project-doc-creator](skills/project-doc-creator/SKILL.md) | 工程文档与 ADR |
| [pyinstaller-packaging](skills/pyinstaller-packaging/SKILL.md) | 冻结打包、宿主依赖与运行验证 |

通用修改从本仓库开始。用户安装目录和项目受管文件由工具更新。模板中的订单夹具供专项测试，普通生成工程仅含可替换示例。仓库不收录真实业务、历史收据、模型、凭据、生产配置或项目验收器。

## 收录边界

[distribution.txt](distribution.txt) 按相对路径列出允许分发的文件。新增文件先审查再登记。Git 忽略不能替代磁盘检查。提交前运行下方测试，另行审阅实际差异、未跟踪文件和第三方授权。扫描只能识别已知特征。

[订单夹具](skills/python-project-scaffold/tests/fixtures/orders/)随 Skill 安装，仅供三轮回归。普通项目只得到可替换的标签示例与所选数据库资产。仅接入 Plan 时只写协作文件。目标项目的业务代码、配置、历史和收据由各项目保管。

## 维护与验收

预览会列出来源版本、已安装的工作区模板版本和各 Skill 内容状态。发现可能降级或版本未知时先核实来源。同版也可能有内容更新。仓库测试比较 Git 和磁盘，离线副本跳过 Git 元数据检查。安装器独立检查 Skill 分发范围，不需要 Git。

```bash
python3 -I -B -m unittest discover -s tests -v
```

测试使用临时 HOME，覆盖安装、幂等、更新、冲突、互斥、故障回退与断开来源后的空白工作区。可选 pytest 默认只发现根 tests。变更模板时根据 [scaffold](skills/python-project-scaffold/SKILL.md) 选择专项测试。提交前检查文件范围、敏感信息和第三方授权，变更受管文件时同步版本、迁移和回退。维护约定见 [AGENTS.md](AGENTS.md)。

按[交付前核对](docs/engineering-workspace-rules.md#交付前核对)同步实际行为、有效证据和文档，按独立验收或回退边界拆分长任务。普通实施请求按交付目标主动维护任务和检查点，显式续接，纯分析不写入。当前仅支持从 0.7.0 直接升级至 0.8.0（旧项目原 `workspace.py` 可经同级 scaffold 薄转发桩平滑升级）。0.6.0 及更早来源先按[支持窗口](skills/engineering-workspace/references/workspace.md)核实历史工具。先在独立副本核实受管摘要、原有能力和本地定制。启用入口依赖限制前核实真实导入路径。

[资源生命周期](skills/engineering-workspace/references/resource-lifecycle.md) · [公开契约与历史迁移](skills/engineering-workspace/references/contracts-and-migrations.md) · [定向验证](skills/engineering-workspace/references/verification.md) · [可观测性](skills/engineering-workspace/references/observability.md) · [安全基线](skills/engineering-workspace/references/security-baseline.md)
