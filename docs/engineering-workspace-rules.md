# 工程协作规则与使用手册

[中文首页](../README.md) · [English](../README.en.md) · **协作总手册（本文）** · [多语言实战指南](language-guides.md) · [维护与 1.0.0 迁移](maintenance-and-migration.md)

> **文档分工（3 篇最小集合）**：
> - **[工程协作规则与使用手册（本文）](engineering-workspace-rules.md)**：一句式触发指令速查、Skill 体系选型、Plan/Session 协作、交付核对与通用工程治理。
> - **[多语言实战指南](language-guides.md)**：Python / Go / Rust 空仓初始化、存量对齐、架构门禁配置与前端/模型/打包项目专项。
> - **[维护与 1.0.0 迁移](maintenance-and-migration.md)**：仅接入 Plan、同步规则、离线导出与备份恢复、`0.7.0 → 1.0.0` 升级清理、规则仓发布验收。

先在规则仓库根目录执行 `python3 -I -B install.py --dry-run`，核对后执行 `python3 -I -B install.py`。以下项目操作均在目标项目根目录新开 Codex 会话执行。文中项目名（`orders`、`notes-service`、`workspace-cli`、`web-app`）与任务名（`batch-export`）均为通用合成示例，使用时替换为实际业务对象。

## 一句式触发指令速查

详细工程规则已沉淀在 `SKILL.md`、`references/` 与项目根 `AGENTS.md` 中，**日常触发无需粘贴长篇规范**。按四要素公式组织成 **≤100 字的一句话**即可：

> **`[$Skill（仅初始化/对齐/专项需要）]` + `动作/模式` + `具体业务对象` + `一句关键边界`**

涉及高风险写操作（`apply` 架构迁移、数据库迁移、正式发布）时，采用**两段式短指令确认**：先发一句只读 `audit` / `plan` 核对范围与回退，确认后再发一句授权实施，无需在单条指令中堆砌规则。

| 场景 | 一句式触发指令（≤100 字，替换加粗对象） | 详参 |
|---|---|---|
| 新建 Python 项目 | 用 `$python-project-engineering` init 建 **orders**（Python 3.12、CLI+SQLite），首条链为**订单登记查询**，先预演。 | [Python 新建](language-guides.md#新建-python-项目) |
| 存量 Python 只读审计 | 用 `$python-project-engineering` audit 当前仓库，只读盘点**订单登记链**的入口、依赖、写入与风险，不改文件。 | [Python 存量对齐](language-guides.md#存量项目对齐) |
| 存量 Python 迁移规划 | 用 `$python-project-engineering` plan 仅规划**订单登记链**迁移，写清现有契约、验收与回退，不改业务代码。 | [Python 存量对齐](language-guides.md#存量项目对齐) |
| 存量 Python 授权实施 | 用 `$python-project-engineering` apply 按已确认计划迁移**订单登记链**，保留公开入口与退出码，验证回读回滚。 | [Python 存量对齐](language-guides.md#存量项目对齐) |
| 存量 Python 单次对齐 | 用 `$python-project-engineering` 审计、规划并迁移**订单登记**单条业务链，保留公开契约，遇冲突即停止汇报。 | [Python 存量对齐](language-guides.md#存量项目对齐) |
| 日常新增业务功能 | 新增**批量导出失败重试**，复用现有 workflow，仅写本域表、成功项不重写，按 AGENTS.md 定向验收。 | [日常新增](language-guides.md#日常新增与第二条业务链) |
| 日常局部修复 | 修复**订单查询的参数校验错误文案**，保持现有命令、退出码与行为不变，按 AGENTS.md 定向验证。 | [需求入口](#2-计划交付核对与会话续接) |
| 纯分析 / 方案评审 | 分析**批量导出失败后的状态转换与回滚风险**，只给建议与证据，不要修改任何文件或新建计划。 | [需求入口](#2-计划交付核对与会话续接) |
| 仅接入 Plan 工作区 | 用 `$engineering-workspace` 仅补当前仓 Plan 工作区，先预览冲突，保留业务代码、配置与原计划。 | [仅接入 Plan](maintenance-and-migration.md#仅接入本地工程协作) |
| 同步最新规则 | 用 `$engineering-workspace` 预览升级受管工作区并增量同步 AGENTS.md 通用规则，保留业务与历史。 | [同步最新规则](maintenance-and-migration.md#同步最新规则到已有项目) |
| 新开会话显式续接 | 读 `plan/README.md` 续接“**批量导出**”任务，核对源码差异与证据适用性，从检查点未完成项继续。 | [换会话续接](#换会话时如何恢复背景) |
| Go 后端初始化 / 审计 | 用 `$go-project-engineering` init 或 audit **notes-service**，统一分层与 DAG 并跑通 `make verify`。 | [Go 实战](language-guides.md#go-项目) |
| Rust Workspace 初始化 | 用 `$rust-project-engineering` init 或 audit **workspace-cli**，检查 crate DAG 与 unsafe 并跑通验证。 | [Rust 实战](language-guides.md#rust-项目) |
| 前端项目开发 / 审计 | 用 `$frontend-engineering` 检查 **web-app** 单向分层与零环，补齐**导出列表状态流**并按 L1/L2 验证。 | [前端与专项](language-guides.md#前端与项目专项) |

## 1. Skill 体系与选型（1.0.0 对称 3+3+4）

用户级源码在 [skills](../skills/)（安装到 `~/.agents/skills/`），按项目选装的专项在 [project-skills](../project-skills/)（显式安装到目标仓 `.agents/skills/`）。

| 层级 | Skill | 核心职责 |
|---|---|---|
| 通用底座（用户级） | [engineering-workspace](../skills/engineering-workspace/SKILL.md) | 跨语言 Plan/Session 工作区维护，以及全仓唯一通用基线（分层、代码设计、数据库设计、契约、资源、可观测性、安全、验证） |
| 通用底座（用户级） | [karpathy-guidelines](../skills/karpathy-guidelines/SKILL.md) | 日常编码自律、先澄清假设与最小外科式变更 |
| 通用底座（用户级） | [project-doc-creator](../skills/project-doc-creator/SKILL.md) | 工程指南、运维手册、文档索引与 ADR 编写 |
| 主力语言（用户级） | [python-project-engineering](../skills/python-project-engineering/SKILL.md) | Python 对称单 Skill（`init`、`audit`、`plan`、`apply`、`db`、`develop`）与 `inspect_project.py` |
| 主力语言（用户级） | [go-project-engineering](../skills/go-project-engineering/SKILL.md) | Go 对称单 Skill（`init`、`audit`、`develop`）、四单文件入口、双级 DAG 与存储适配 |
| 主力语言（用户级） | [rust-project-engineering](../skills/rust-project-engineering/SKILL.md) | Rust 对称单 Skill（`init`、`audit`、`develop`）、Workspace Crate DAG 与 `unsafe` 隔离 |
| 业务专项（项目选装） | [ai-model-inference](../project-skills/ai-model-inference/SKILL.md) | 模型推理适配、多后端物理隔离、租约与设备核验（原则跨语言通用） |
| 业务专项（项目选装） | [ui-polish-system](../project-skills/ui-polish-system/SKILL.md) | 页面视觉层次、交互反馈、响应式与设计系统评审 |
| 业务专项（项目选装） | [frontend-engineering](../project-skills/frontend-engineering/SKILL.md) | React/TS/Vite 单向分层与零循环门禁、契约联动及 Playwright 分级回归 |
| 交付专项（项目选装） | [pyinstaller-packaging](../project-skills/pyinstaller-packaging/SKILL.md) | Linux PyInstaller 冻结打包、宿主动态库、ABI 与启动验收 |

- `engineering-workspace` 与 `python-project-engineering` 要求双方同版 `1.0.0`；其他 Skill 独立演进。
- 不要把用户级 Skill 复制到项目 `.agents/skills/`（会产生遮蔽告警），详见 [维护与 1.0.0 迁移](maintenance-and-migration.md#100-使用与迁移)。

## 2. 计划、交付核对与会话续接

### 从需求选择工作方式

| 需求类型 | 推荐动作 | 预期产出 |
|---|---|---|
| 只讨论方案 / 纯分析 | 明确“只给建议，不修改文件” | 分析结论与依据，不创建计划或改动文件 |
| T1 局部修复 | 直接描述缺陷与契约约束 | 局部差异与定向验证，通常无需新建计划 |
| T2 跨模块 / 跨会话交付 | 从 `plan/README.md` 查重，复用或创建 `plan/active/<kebab-case>.md` | 一次交付一页任务与唯一检查点 |
| T3 迁移 / 不可逆 / 分阶段 | 升为 T3，补齐前置依赖、授权边界、停止条件与回退方案 | 先过确认，再按授权分步实施 |
| 暂停 / 关闭任务 | 原位更新检查点；结项后归档至 `plan/archive/<年份>/` 并更新索引 | 可从历史索引追溯最终决定与证据 |

### 一次交付一页与知识分层

| 知识类型 | 维护位置 | 更新时机 |
|---|---|---|
| 入口、边界与门禁 | 仓内根 `AGENTS.md` | 规则或公开入口变化 |
| 稳定业务与协议事实 | 仓内 `docs/`（`architecture.md`、`api.md`、`deployment.md` 等） | 对应公开行为变化 |
| 长期不可逆架构决策（ADR） | 纳入 Git 的 `docs/adr/NNNN-<topic>.md` | 发生不可逆架构、协议或存储选型决定 |
| 模块本地协作台账 | 本地 `plan/areas/` | 同一能力多轮迭代需要跨任务线索 |
| 活跃进度与唯一检查点 | 本地 `plan/active/<task>.md` 顶部“当前续接检查点” | 范围、决定、阶段、证据或阻塞变化时 |
| 最新协作验证结果 | 本地 `plan/verification/`（产品验收按项目约定） | 同场景只保留当前有效结果，正式交付独立留存 |

- **未点名 Plan 的日常任务**：普通实施请求按交付目标主动判级维护；只分析或禁止写入时不落盘；无工作区时沿用目标仓约定，不擅自安装。索引达 6144 字节先精简结项细节，上限 8192 字节。

### 交付前核对

1. **反查差异与风险边界**：从最新要求与真实入口核对工作树差异；补充同一目标时修订原决定并注明被取代范围；风险升高先提级并停在未授权边界。
2. **核实证据适用性**：逐项核对候选、环境、输入与断言；仅复用范围完全一致的原始实测，受影响的旧成功只作基线。区分实测、复用、失败、枚举、跳过与未执行；失败时保留现场并说明首因。
3. **同步受影响文档**：只更新实际变化的稳定契约，不预建空文档，未兑现承诺留在任务页。
4. **原位维护唯一检查点**：仅在发生变化时更新（建议 10–30 行），标明阶段链接、决定与理由、有效证据、阻塞与下一步；等外部条件移入等待区并写明解除条件。并行编辑先重读合并。
5. **验收后再结项**：未通过验收保持开放；通过后归档原页、修正内外链接与能力引用并回读确认。

### 长任务如何拆分

100–300 行保留单页，300–500 行核对定位效率，超过 500 行评估拆分但不自动截断。单次验收与单次回退可保留单页；若同时含可独立交付项和需另行授权的迁移，则拆为父子页：

- **父页**：只保留总目标、子页引用、集成验收与回退边界，不复制子页进度；必需子项未验时不能关闭。
- **子页**：各自维护独立候选、验收、授权、阻塞、回退与唯一检查点，每个目标在索引只登记一次。
- **能力页**：仅汇总跨任务稳定决定，不承担执行目标。

### 换会话时如何恢复背景

工作区采用**显式续接**（无自动注入 Hook，历史记录不授予写操作权限）：
- 继续原对话：用 `/resume` 选择原会话。
- 新建对话继续任务：`/new` 后发送下方一句式指令（仅了解背景把末句改为“只梳理背景，不实施”）：

```text
读 plan/README.md 续接“批量导出”任务，候选不唯一先列出；核对源码差异与证据适用性，从未完成项继续。
```

```bash
python3 -I -B plan/tools/session.py list
python3 -I -B plan/tools/session.py show
python3 -I -B plan/tools/session.py show batch-export
python3 -I -B plan/tools/session.py show --area engineering
python3 -I -B plan/tools/check.py
```

## 3. 通用工程治理与验证分级

跨语言完整规范见 `engineering-workspace/references/`：[分层总览](../skills/engineering-workspace/references/architecture.md) · [通用代码设计](../skills/engineering-workspace/references/code-design.md) · [通用数据库设计](../skills/engineering-workspace/references/database-design.md) · [资源生命周期](../skills/engineering-workspace/references/resource-lifecycle.md) · [契约与迁移](../skills/engineering-workspace/references/contracts-and-migrations.md) · [可观测性](../skills/engineering-workspace/references/observability.md) · [安全基线](../skills/engineering-workspace/references/security-baseline.md) · [定向验证](../skills/engineering-workspace/references/verification.md)。

### 跨语言统一顶层命令契约（`Makefile`）与 LSP 边界

Python、Go、Rust 三个 `init_*` 脚本均默认生成同一组 5 个顶层目标，本地交付与 CI（示例见[定向验证](../skills/engineering-workspace/references/verification.md)）统一调用 `make verify`：

```makefile
.PHONY: fmt lint test arch verify

fmt:
	uv run ruff format --check .

lint:
	uv run ruff check .

test:
	uv run python -m unittest discover -s tests

arch:
	uv run python -I -B tests/architecture/inspect_project.py --target . --check

verify: fmt lint test arch
```

- Go 仓对应 `gofmt`/`go vet`/`golangci-lint`/`govulncheck`/`go test ./...`；Rust 仓对应 `cargo fmt`/`cargo clippy`/`cargo test`/`cargo deny`/`check_workspace_dag.py`。
- **LSP 与 CLI 边界**：宿主提供 LSP（`pyright`/`gopls`/`rust-analyzer`/`vtsls`）时优先用 LSP 查定义、引用与诊断；交付证据一律以 `make verify` 等无状态确定性 CLI 实跑为准，不在构建或 CI 脚本中管理 LSP 进程。

### 仓内长期决策记录（`docs/adr/0001-database-choice.md`）

```markdown
# ADR-0001：单机持久化选用 SQLite WAL 模式

- 状态：Accepted（2026-01-15）
- 背景：`orders` 服务为单节点部署，读写以短事务为主，需零外部运维依赖与强一致回滚。
- 决定：采用 SQLite + WAL 模式，统一由 `db/` 持有连接与事务边界，禁止业务层直连 SQL。
- 后果：单机部署极简且测试可隔离回放；未来演进多节点并发写时另立 ADR 迁至 PostgreSQL。
- 备选方案：PostgreSQL（当前阶段运维成本高于收益，暂不引入）。
```

### 项目 `.codex/rules/project.rules` 最小安全基线

仅拦截高风险前缀（依赖管理、数据库客户端、服务启停、发布脚本），**禁止跨项目复制其他仓库绝对路径或 DSN**，且禁止 `decision = "allow"` 与“必须确认”自相矛盾（如禁止给 `python3 -c` 配 `allow`）：

```python
# .codex/rules/project.rules（通用最小示例）
prefix_rule(
    pattern=["uv", ["add", "remove", "lock", "sync"]],
    decision="prompt",
    justification="修改依赖或虚拟环境前需人工确认",
)
prefix_rule(
    pattern=[["sqlite3", "psql"], []],
    decision="prompt",
    justification="直接访问数据库客户端前需确认只读或写入范围",
)
prefix_rule(
    pattern=["systemctl", ["start", "stop", "restart", "reload"]],
    decision="prompt",
    justification="变更服务状态前需人工确认",
)
```

### 验证等级（L0–L3）与回收边界

| 等级 | 适用范围 | 典型验收内容 |
|---|---|---|
| **L0** | 文档或规则变更 | 路径、链接、锚点、差异与命令核查 |
| **L1** | 可独立验证的实现 | 受影响单测、类型、lint 与静态依赖门禁 |
| **L2** | 工程、写入、迁移与状态流转 | 隔离夹具验证成功、典型失败、产物、回滚与新进程回读 |
| **L3** | 已明确授权的专项 | 先约定平台、输入、轮次、指标与停止条件 |

运行结束须等待子进程退出，仅回收带归属标记的本轮临时区；正式交付、回退材料、受保护模型、历史原库与共享归档不得按大小清理。
