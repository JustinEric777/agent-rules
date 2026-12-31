# 工程协作规则与使用手册

[中文首页](../README.md) · [English](../README.en.md) · [工作区源模板](../skills/engineering-workspace/assets/workspace/plan/)

先在规则仓库根目录执行 `python3 -I -B install.py --dry-run`，核对后执行 `python3 -I -B install.py`。以下项目操作从目标项目根目录执行。文中的路径、项目名（`orders`、`notes-service`、`workspace-cli`、`web-app`）与任务名（`batch-export`）均为通用合成示例，使用时替换为实际项目内容。

**直接复制会话指令**　[一句式速查](#一句式触发指令速查) · [新建项目](#新建-python-项目) · [对齐存量项目](#存量项目单次会话对齐) · [日常开发](#日常新增命令或业务能力) · [Go / Rust / 前端](#多语言与前端项目使用示例) · [只接入 Plan](#仅增加本地工程协作) · [同步最新规则](#同步最新规则到已有项目) · [换会话](#换会话时如何恢复背景)

在目标项目根目录新开 Codex 会话。将 `text` 代码块发给 Codex，替换其中的业务目标和授权范围。`bash` 代码块用于终端手动操作。Agent 已完成的步骤无需再手动执行。

## 一句式触发指令速查

详细工程规则已沉淀在对应 `SKILL.md`、`references/` 与项目根 `AGENTS.md` 中，**日常触发无需粘贴长篇规范**。按四要素公式组织成 **≤100 字的一句话**即可：

> **`[$Skill（仅初始化/对齐/专项需要）]` + `动作/模式` + `具体业务对象` + `一句关键边界`**

涉及高风险写操作（`apply` 架构迁移、数据库迁移、正式发布）时，采用**两段式短指令确认**：先发一句只读 `audit` / `plan` 核对范围与回退，确认后再发一句授权实施，无需在单条指令中堆砌规则。

| 场景 | 一句式触发指令（≤100 字，替换加粗对象） |
|---|---|
| 新建 Python 项目 | 用 `$python-project-scaffold` 建 **orders**（Python 3.12、CLI+SQLite），首条链为**订单登记查询**，先预演。 |
| 存量 Python 只读审计 | 用 `$python-project-alignment` audit 当前仓库，只读盘点**订单登记链**的入口、依赖、写入与风险，不改文件。 |
| 存量 Python 迁移规划 | 用 `$python-project-alignment` plan 仅规划**订单登记链**迁移，写清现有契约、验收与回退，不改业务代码。 |
| 存量 Python 授权实施 | 用 `$python-project-alignment` apply 按已确认计划迁移**订单登记链**，保留公开入口与退出码，验证回读回滚。 |
| 存量 Python 单次对齐 | 用 `$python-project-alignment` 审计、规划并迁移**订单登记**单条业务链，保留公开契约，遇冲突即停止汇报。 |
| 日常新增业务功能 | 新增**批量导出失败重试**，复用现有 workflow，仅写本域表、成功项不重写，按 AGENTS.md 定向验收。 |
| 日常局部修复 | 修复**订单查询的参数校验错误文案**，保持现有命令、退出码与行为不变，按 AGENTS.md 定向验证。 |
| 纯分析 / 方案评审 | 分析**批量导出失败后的状态转换与回滚风险**，只给建议与证据，不要修改任何文件或新建计划。 |
| 仅接入 Plan 工作区 | 用 `$engineering-workspace` 仅补当前仓 Plan 工作区，先预览冲突，保留业务代码、配置与原计划。 |
| 同步最新规则 | 用 `$engineering-workspace` 预览升级受管工作区并增量同步 AGENTS.md 通用规则，保留业务与历史。 |
| 新开会话显式续接 | 读 `plan/README.md` 续接“**批量导出**”任务，核对源码差异与证据适用性，从检查点未完成项继续。 |
| Go 后端初始化 / 审计 | 用 `$go-project-engineering` init 或 audit **notes-service**，统一分层与 DAG 并跑通 `make verify`。 |
| Rust Workspace 初始化 | 用 `$rust-project-engineering` init 或 audit **workspace-cli**，检查 crate DAG 与 unsafe 并跑通验证。 |
| 前端项目开发 / 审计 | 用 `$frontend-engineering` 检查 **web-app** 单向分层与零环，补齐**导出列表状态流**并按 L1/L2 验证。 |

## 谁负责维护

| 要改的内容 | 修改位置 | 如何生效 |
|---|---|---|
| 共用 Skill、设计规范、生成器 | 本仓库 `skills/<名称>/` | 先在规则仓库验证，再执行安装器。用户目录只作为安装副本 |
| Plan 工具、空白模板、测试 | [engineering-workspace 的工作区模板](../skills/engineering-workspace/assets/workspace/plan/) | 受管变更提供版本、迁移和回退。先安装，再逐个项目预览升级 |
| 真实任务、决策、项目特例及收据 | 目标项目的 AGENTS.md、docs 和 plan | 本地更新，禁止反向同步到通用模板 |
| 业务代码、产品测试与门禁 | 目标项目 | 依据现有契约单独变更和验收，产品可脱离个人工具运行 |

## 发布前的四项核对

1. **分发清单与磁盘**　在规则仓库根逐项审查新增路径，再更新 [distribution.txt](../distribution.txt)。每行一个排序且唯一的相对路径。只收录通用工程能力与必要合成测试。检查忽略文件，排除个人配置、项目源码、历史、交付、模型及凭据。任何未知文件、链接、异常文件或疑似敏感内容都需先查明来源。缓存不能用来存放项目资料。
2. **Git 候选**　运行 `python3 -I -B -m unittest discover -s tests -v`。在 Git 仓库中核对已跟踪和未忽略的新文件，处理缺失、未合并、部分暂存和忽略差异。另用 git status、git diff 及 git diff --cached 人工审阅内容。无 Git 的离线副本只证明该副本自身，无法证明 Git 收录情况。
3. **用户安装**　使用干净候选和临时 HOME，先预览，再实际安装。核对六项文件与登记摘要，然后再预览。安装器预检技能目录，无需 Git。版本描述工作区协议，内容摘要决定是否更新。版本未知或可能降级时先核对可信来源、备份和范围。安装器不替项目切换工作区。更换机器应携带完整的规则仓库和分发清单。
4. **生成项目**　测试仅接入 Plan 与初始化空项目。前者保留既有文件，后者生成最小标签示例和按需选择的数据库参考资产。隔离订单实现位于 scaffold 的 tests/fixtures/orders，随 Skill 测试一起安装，仅由 tests/order_sample.py 装入临时工程。它和测试数据不得出现在新项目。执行生成项目的普通测试，核对架构断言确实运行。

自动检查只验证路径、已知敏感特征和可执行断言。新增实现的业务归属、脱敏、授权和第三方声明需人工评审。发现异常先停止分发，核对原件和影响范围。不能把本机未知文件批量登记、隐藏或复制到目标。规则仓库的测试和应用自己的验收分别维护。

## 1. 从需求选择入口

| 你想做什么 | 可直接发给 Codex 的指令 | 应看到的结果 |
|---|---|---|
| 只讨论方案 | 分析批量导出失败后的状态变化，只给建议，不修改文件。 | 分析和证据，未创建计划 |
| 局部修复 | 修复导出列表的错误文案，保持操作行为不变，按 AGENTS.md 定向验证。 | 局部差异和结果，通常无需新计划 |
| 新增功能 | 实现批量导出失败重试。成功项不重复写入，失败保留成品。先查原计划，再按项目规则实施和验收。 | 一次交付一份任务页，必要时关联多个能力 |
| 先要计划 | 只规划批量导出失败重试。复用或新建 plan/active/ 下的计划，登记索引，给我执行指令。 | 可回读的文件路径、完成标准、风险与下一步 |
| 执行计划 | 执行 plan/active/batch-export.md，从唯一检查点继续。验证未覆盖的行为，完成后更新决定、证据与剩余项。 | 代码、定向证据与更新后的检查点 |
| 暂停与换会话 | 保存当前检查点，记录决定及理由、证据范围、阻塞和下一步。不要新建会话副本。 | 在原任务页原位更新 |
| 关闭任务 | 核对完成标准，整理最终决定和收据，更新能力页与历史索引，将已结项任务移出活跃入口。 | 可从历史索引追到结果 |

批量导出仅为指令示例，按实际任务替换。以目标项目的 AGENTS.md 为准。聊天里的计划列表不会自行生成文件，要求落盘时请指明路径。

## 2. 计划、背景与会话切换

### 一次交付一页

| 级别 | 判定条件 | 记录深度 |
|---|---|---|
| T1 | 本轮可闭环的局部修改 | 直接报告，仅改变已有任务状态时更新原页 |
| T2 | 独立验收、跨模块或跨会话，满足一项 | 从唯一索引 `plan/README.md`按目标、能力和完成条件查重。在 `plan/active/<kebab-case>.md` 复用或创建，登记能力引用 |
| T3 | 迁移、分阶段交付、不可逆操作 | 增加前置依赖、授权范围、停止条件和回退方案 |

例如，导出增加失败重试通常沿用同一交付页。数据库迁移有独立完成和回退条件时另建计划。按能力查找归属，避免按每次对话切分。写前检查并行修改，写后回读任务页和索引。

| 知识 | 维护位置 | 更新时机 |
|---|---|---|
| 入口、边界和保护措施 | 根 AGENTS.md | 规则改变 |
| 稳定业务事实 | 按需建立 docs/architecture.md、workflow.md、api.md、deployment.md、sdk.md | 对应实现改变时更新相关章节 |
| 长期架构取舍（ADR） | 纳入 Git 的 `docs/adr/NNNN-<topic>.md` | 发生不可逆架构、协议或存储选型决定时新增或标记替代 |
| 模块协作台账 | 本地 `plan/areas/` | 同一能力反复迭代时记录本地协作线索 |
| 当前状态 | 任务页顶部的“当前续接检查点” | 范围、关键决定、阶段、证据、阻塞变化，暂停或交付前 |
| 结果与交付 | `plan/archive/README.md` 与原任务页 | 结项时核对引用与验收范围 |
| 最新验证结果 | 产品按项目约定存放，协作结果在 `plan/verification/` | 同一场景只保留当前结果，正式交付独立留存 |

检查点应写明目标、有效决定及理由、已完成事项、证据适用的候选与输入、未验范围、阻塞和下一步。保留一处。结项时将有长期价值的新任务归入 `plan/archive/<年份>/` 并修正内外链接。被外部引用的旧记录保留原位。索引达到 6144 字节先精简结项细节，上限 8192 字节。

### 未点名 Plan 的日常任务

用户请求实施时按上表主动维护。只分析、只给建议或禁止写入时不修改文件。只规划限用户约定的输出，明确不建页时不创建。没有工作区沿用目标仓库约定，不擅自安装。小修发现需迁移持久化数据时先提升为 T3，列停止、授权和可恢复来源，再继续允许的步骤。

### 交付前核对

1. 从最新要求与真实入口反查工作树差异。按目标、能力、候选范围与完成条件复用任务。先写新页再登记。补充同一目标时修订原决定，注明被取代的范围。若风险升高，先提级并停在未授权的边界。
2. 逐项核对候选、环境、输入和断言。只复用范围相同的原始实测，受影响的旧成功仅作基线。区分实测、复用、失败、枚举、跳过和未执行。失败时保留现场并说明首因和下一项验证。
3. 按公开行为更新已有文档。职责与依赖归 architecture，状态与重试归 workflow，HTTP 请求和错误归 api，命令行 SDK 的参数、双流和退出码归 sdk，配置与恢复归 deployment。沿用项目已有命名。纯内部重构只更新实际受影响的章节，不预建空文件。未兑现的承诺留在任务中。
4. 只在发生变化时更新任务页唯一检查点，建议 10–30 行。核对阶段链接、决定与理由、候选、有效证据、阻塞及下一步。普通暂停仍在活跃区。等外部条件时移至等待区，注明解除条件和恢复动作。并行编辑须先重读合并，无法确认时停写并报告未保存内容和恢复方法。
5. 核对验收、必要文档和依赖。未完成时保持开放。通过后归档原页，修正内外链接、历史索引和能力引用。写后回读并检查导航。以上检查由 Agent 按实际变化执行，无须逐轮报告或另存聊天记录。异常退出可能丢失尚未写入的进展。

例如，用户要求 CLI 和 HTTP 共用批量导出重试。先查重，建立或沿用 batch-export。补充“取消不重试”后修订同一验收条件。若 CLI 通过但 HTTP 仍重试，旧成功失效，记录当前失败，保留既有成功项保护。暂停时明确失败输入与下一步。续接后先核对最新候选和授权，修复共享用例，再验证双端调用次数和取消响应。更新实际流程和协议说明后再归档。

### 长任务如何拆分

通常 100–300 行可保留单页，300–500 行先看能否快速定位下一步。超过 500 行沿用现有提醒。先压缩当前结论和重复叙述，保留审计依据与外部引用。一次验收、一次回退的长任务可以保留。一个小任务若同时含可独立交付的查询和另需授权的历史迁移，也应分开。

| 页面 | 保留内容 | 续接与关闭 |
|---|---|---|
| 父页 | 总目标、依赖与子页引用、集成验收、回退边界 | 不复制子进度。仅在有独立集成动作时作为可执行目标。必需子项未验时不能关闭 |
| 子页 | 独立候选、验收、授权、阻塞、回退和唯一检查点 | 每个目标只登记一次。父子互引，归档时更新指向 |
| 能力页 | 跨任务稳定决定和导航 | 仅汇总且无独立交付的主题用能力页承载，不创建空父任务 |

例如查询可以先交付，迁移必须等授权和隔离副本。查询放活跃区，迁移放等待区，父目标若也受同一外部条件阻塞则登记等待并注明依赖。所有 active 下的任务都要登记。若拆分会令仅作汇总的旧页被误选，先保留一个可执行主任务和其中的顺序步骤，等边界明确再拆。没有外部条件时不虚设等待项。拆前列出原章节、归属、依赖、验收、阻塞与回退。既有项目先只读提供映射，取得授权后再移动原件。

### 换会话时如何恢复背景

工作区采用显式续接，没有自动注入 Hook。使用交互式 Codex CLI 时，只有能单独识别并验证 `/new` 才考虑自动化。普通启动、恢复、清屏、压缩、分叉和其他客户端都不触发。历史记录不授予操作权限。

- **继续原对话**　使用 `/resume` 选择原会话，无需再注入索引。
- **新建对话后继续任务**　先输入 `/new`，再发送下方文字。若仅了解背景，将末句改为“只梳理背景，不实施”。
- **没有历史**　从仓库 README、AGENTS.md、正式文档和当前源码开始。不要借用另一项目或 worktree 的任务。

```text
读 plan/README.md 续接“批量导出”任务，候选不唯一先列出；核对源码差异与证据适用性，从未完成项继续。
```

在项目根运行这些只读命令。任务名使用已登记的文件名，去掉 .md。无工具时直接读索引和对应任务。

```bash
python3 -I -B plan/tools/session.py list
python3 -I -B plan/tools/session.py show
python3 -I -B plan/tools/session.py show batch-export
python3 -I -B plan/tools/session.py show --area engineering
python3 -I -B plan/tools/check.py
```

list 对等待项标注“待外部条件”。明确指定任务优先。无指定时仅继续唯一匹配的可执行任务，只有等待项时说明解除条件。多个候选、并行终端或目标冲突先列出，不能用时间、PID 或历史授权推断当前任务。归档仅供查阅。

“项目背景”只梳理现状，“续接”或“续接 任务名”读取索引和指定检查点。“保存检查点”和“关闭当前任务”要求 Agent 写入。先核对文件摘要与并行变更，先写任务页再登记并回读。上述短语均为自然语言。脚本只读，无退出时自动写入。

## 3. 用同一套规范开发

### 选择 Skill

通用源码在本仓库的 [skills](../skills/) 中。用户安装位置为 `~/.agents/skills/<名称>/`。可选的通用专项由 [project-skills](../project-skills/) 统一维护，按项目安装到 `.agents/skills/<名称>/`。某个项目特有的能力由该项目自行管理。

| 范围 | Skill | 何时使用 |
|---|---|---|
| 用户 | [engineering-workspace](../skills/engineering-workspace/SKILL.md) | 跨语言 Plan/Session 工作区接入、升级、恢复及通用工程基线 |
| 用户 | [karpathy-guidelines](../skills/karpathy-guidelines/SKILL.md) | 日常编码与最小变更 |
| 用户 | [python-project-scaffold](../skills/python-project-scaffold/SKILL.md) | 新建 Python 工程或首次建立 Python 骨架 |
| 用户 | [python-project-alignment](../skills/python-project-alignment/SKILL.md) | 已有 Python 工程统一架构，按 audit、plan、apply 指明范围 |
| 用户 | [python-db-engineering](../skills/python-db-engineering/SKILL.md) | SQLite 或 PostgreSQL 连接、schema、事务、仓储和回滚 |
| 用户 | [go-project-engineering](../skills/go-project-engineering/SKILL.md) | Go 工程空仓 init、存量只读 audit 与日常开发评审（四单文件入口、双级 DAG、存储规范） |
| 用户 | [rust-project-engineering](../skills/rust-project-engineering/SKILL.md) | Rust Cargo Workspace 空仓 init、只读 audit 与日常评审（Crate DAG、unsafe 隔离、存储规范） |
| 用户 | [project-doc-creator](../skills/project-doc-creator/SKILL.md) | 系统创建或整理工程指南、ADR 和运维手册 |
| 用户 | [pyinstaller-packaging](../skills/pyinstaller-packaging/SKILL.md) | Linux 冻结、宿主动态库、ABI 与启动验收 |
| 项目选装 | [ai-model-inference](../project-skills/ai-model-inference/SKILL.md) | 有模型推理适配、多后端隔离、缓存或加载和释放需求 |
| 项目选装 | [ui-polish-system](../project-skills/ui-polish-system/SKILL.md) | 有复杂交互、页面视觉或设计系统需求 |
| 项目选装 | [frontend-engineering](../project-skills/frontend-engineering/SKILL.md) | 有 React/TS/Vite 前端单向分层、零循环门禁、契约联动或 Playwright 分级测试需求 |

小改动按根规则同步文档。未涉及推理、打包、发布、Go、Rust 或 UI 时无需启动相应专项。`engineering-workspace`、`python-project-scaffold` 与 `python-project-alignment` 要求三方同版 `0.8.0`。选择数据库时按需读取同级 `python-db-engineering/assets`。其他 Skill 独立使用。

### 为项目安装或更新专项

在规则仓库根指定已有目标。以下示例只安装推理 Skill。仅需界面能力时替换名称，两项都需要时再追加 `--skill ui-polish-system`。

```bash
python3 -I -B install.py --project /path/to/project --skill ai-model-inference --dry-run
```

核对目标、已选名称和冲突后去掉 --dry-run。已有同名改动先独立备份并保留本地差异。选装和更新共用命令，未选项不删除。安装只写项目的 .agents，项目登记和更新原件也在该目录。不要把用户级 Skill 复制到项目 `.agents/skills/`（会产生遮蔽告警），定期核对并按需清理确认不再需要的 `.agent-rules-*` 更新备份目录。检查目标项目的 Git 策略和新会话发现结果。需要跨项目修改时只改规则仓库源码。项目的具体工厂签名、模型路径、主题和测试入口留在项目规则中。

### 项目 `.codex/rules/project.rules` 最小安全基线

若项目本地配置 Codex 执行规则，仅拦截高风险前缀（依赖管理、数据库写客户端、服务启停、发布脚本），**禁止跨项目直接复制其他仓库的绝对路径、数据库 DSN 或专属子代理**，并确保 `decision = "allow"` 不与“必须确认”的说明自相矛盾（例如禁止对 `python -c` 配 `allow`）。`audit.py` 会以只读方式报告 `.agents/` 遮蔽与 `.codex/` 串味线索。

```python
# .codex/rules/project.rules（通用最小示例，按项目实际命令调整）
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
    justification="变更本地或托管服务状态前需人工确认",
)
```

- **明确反例 1**：禁止写 `prefix_rule(pattern=["python3", "-c"], decision="allow", ...)`，否则可绕过其他写操作确认。
- **明确反例 2**：禁止在规则注释或路径中粘贴其他仓库的绝对路径、连接串或私人脚本路径。

### 代码与模块边界

- CLI 独立入口采用 `cli/cli.py` 中的 `main(argv)` 和模块执行保护。根布局用 `python -m cli.cli`，安装布局带完整包名。默认只保留空的包标记和这一个实现文件，按职责组织函数。仅独立生命周期或真实协议复用才拆辅助文件，不创建重复入口。
- 需要具体依赖时只用一个 `bootstrap.py`，位于源码根或 `src/<包名>/` 内。CLI 与 HTTP 复用同一装配，不建 bootstrap 目录。无装配需求可省略。存量项目先查公开调用和部署契约，授权后再调整。
- HTTP 路由集中登记。单数目录 handler、request、response、middleware 按需分工，协议模型不反向依赖处理器。workflow 编排用例，领域模块拥有规则，bootstrap 负责资源与装配，db 和 store 分管数据库及文件写入。
- 编码、类型、异常、时间、资源与事务按[代码风格](../skills/python-project-scaffold/references/coding-style.md)核对。存量文件记录基准差异，避免无关重排。
- 采用目标项目的真实门禁。模板项目按实际包配置 `tool.engineering.modules`、`public` 和 `allowed`。跨语言项目推荐在根 `Makefile` 或 `justfile` 暴露统一顶层命令契约（`fmt`、`lint`、`test`、`arch`、`verify`），让不同技术栈保持一致的本地与 CI 验证入口。可观测性与安全供应链要求见[可观测性基线](../skills/engineering-workspace/references/observability.md)与[安全基线](../skills/engineering-workspace/references/security-baseline.md)。静态检查不能证明动态导入、运行时依赖或跨进程契约。

**跨语言统一顶层命令契约示例（`Makefile`）**

```makefile
.PHONY: fmt lint test arch verify

fmt:
	ruff format --check .

lint:
	ruff check .

test:
	python3 -B -m unittest discover -s tests -v

arch:
	python3 -I -B plan/tools/inspect_project.py --target . --check

verify: fmt lint test arch
```

*(Go 仓将命令替换为 `gofmt`/`golangci-lint`/`go test ./...`，Rust 仓替换为 `cargo fmt --check`/`cargo clippy`/`cargo test`/`check_workspace_dag.py`，顶层目标名保持一致。)*

**仓内长期决策记录示例（`docs/adr/0001-database-choice.md`）**

不可逆架构、协议或存储选型写入纳入 Git 的 `docs/adr/NNNN-<topic>.md`（区别于记录临时协作线索的本地 `plan/areas/`）：

```markdown
# ADR-0001：单机持久化选用 SQLite WAL 模式

- 状态：Accepted（2026-01-15）
- 背景：`orders` 服务为单节点部署，读写以短事务为主，需零外部运维依赖与强一致回滚。
- 决定：采用 SQLite + WAL 模式，统一由 `db/` 持有连接与事务边界，禁止业务层直连 SQL。
- 后果：单机部署极简且测试可隔离回放；若未来演进为多节点并发写入，需另立 ADR 迁至 PostgreSQL。
- 备选方案：PostgreSQL（当前阶段运维成本高于收益，暂不引入）。
```

### 日常代码设计

先从 AGENTS.md 的职责地图定位入口、规则所有者与写入路径，再查架构表。无状态计算保留为函数。具名快照选 dataclass，按值相等的业务值在创建时校验。有业务身份和状态转换时由实体保护规则。用例协调事务，确有多个操作共享依赖时用 Service。Repository 映射持久化，Store 管文件，bootstrap 装配并释放资源。入口映射错误，未知故障保留异常链。

单个回调先用 Callable，有一组相关操作再用最小 Protocol。共享实现和运行期限制都必要时考虑抽象基类。真实算法变体、复杂创建、外部协议转换分别考虑 Strategy、Factory、Adapter。评审时说明删掉抽象会失去的行为。避免重复传回调、空转发与凭类数量判优劣。详见[代码设计](../skills/python-project-scaffold/references/code-design.md)。

### DDD、依赖方向与第二条需求

先读[架构原则](../skills/python-project-scaffold/references/architecture.md)和[职责与依赖方向](../skills/python-project-scaffold/references/module-boundaries.md)。产品配置和架构门禁由目标项目维护。工作区升级只处理本地协作文件。变更已有产品门禁须独立评审。

1. 写明用例、状态、业务不变量、失败结果和数据所有者。先查原模块。相同语义扩展原规则，换协议或介质只增适配器，独立生命周期才拆业务领域。简单规则可用函数，无须生成全部 DDD 模式。
2. 项目架构表登记能力、公开接口、唯一写入路径、事务及失败验收。入口调用 workflow 或装配入口，workflow 仅依赖领域与契约，bootstrap 注入 db/store。跨域只依赖公开模块。把跨域流程放到用例层，禁止穿透他域私表。
3. 在 pyproject.toml 的 tool.engineering 下按完整模块名前缀登记 modules，例如 orders 对应 domain:orders。public 列举 orders.public 等允许跨域导入的精确模块。allowed 只能收窄角色方向。分别检查文件、职责模块、业务上下文的有向图，禁止为过关扩大允许列表或排除源码。
4. 盘点时核对实际代码树与 modules、skipped、excluded，审查所有可能的写入及动态调用。静态检查无法证明 SQL 的实际目标、封装调用、所有动态绑定、未扫描代码与业务语义正确。使用真实入口验证事务、失败保留及新进程回读。风格报告按配置推断，可信项目用 ruff check --show-settings 文件路径核对生效配置。
5. [合成订单夹具](../skills/python-project-scaffold/tests/fixtures/orders/)依次演示登记与查询、独立履约、取消及状态迁移。[专项测试](../skills/python-project-scaffold/tests/order_sample.py)在临时工程验证三轮数据、写后回滚和新进程回读。普通项目只生成可替换的标签示例。

**Python `0.7.0` 进阶 `[tool.engineering]` 配置示例（`pyproject.toml`）**

```toml
[tool.engineering]
public = ["orders.public.*"]
# 限制底层驱动仅允许由唯一所有权包导入，防止业务层绕过存储层
single_owner_imports = { "sqlite3" = ["db"] }
# 禁止不同推理后端或互斥子包交叉导入
isolated_packages = [["model.onnx", "model.openvino"]]

[tool.engineering.modules]
cli = "cli"
api = "api"
sdk = "sdk_entry"
bootstrap = "bootstrap"
workflow = "workflow"
orders = "domain:orders"
fulfillment = "domain:fulfillment"
pipeline = "ai_pipeline"
model = "ai_model"
db = "db"
store = "store"
logging = "logging"
```

```bash
python3 -I -B plan/tools/inspect_project.py --target . --check
```

```text
在 orders 新增履约能力：由 workflow 协调订单与发货，履约只写本域表，保留旧入口并验回读与回滚。
```

- 后续接入取消等跨域流转时，再补充一句由订单领域决定合法状态、发货与状态更新共用事务，并注入写后故障验回滚。

### 日常新增命令或业务能力

已有项目直接描述需求即可。局部修改按项目根规则处理，跨模块交付按[任务判级](#一次交付一页)维护原计划或建页。以下示例假定 HTTP 已提供查询用例。

```text
给现有 CLI 增加按订单号查询命令，复用 HTTP 已有 workflow 用例、只读不写，验帮助、参数错与两端一致。
```

- 已有入口规则与装配约定已在 `AGENTS.md` 中声明，无需在指令里重复；若新增需求改变业务状态，补写谁能写入以及失败后如何回读。出现独立生命周期时参考[第二条业务链](#ddd依赖方向与第二条需求)。

### 多语言与前端项目使用示例

Go 与 Rust 已升格为用户级主力语言 Skill（自带一键 `init` 骨架与只读 `audit`），前端按项目选装 `frontend-engineering`；三者统一复用同级 `engineering-workspace`（`--profile general`）的 Plan/Session 协作机制。

#### Go 后端（`notes-service`）

1. 在空目录用用户级 `go-project-engineering` 生成最小分层骨架，再按需接入 `engineering-workspace`（纯 `go.mod` 仓默认自动选用 `general`，省略 Python 检查器）：

```bash
G="$HOME/.agents/skills/go-project-engineering"
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$G/scripts/init_go_project.py" --target "$PWD" --module example.com/notes-service --name notes --dry-run
python3 -I -B "$G/scripts/init_go_project.py" --target "$PWD" --module example.com/notes-service --name notes
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
```

2. 生成骨架内置四单文件入口（`cmd/notes/main.go`、`internal/cli/command.go`、`internal/bootstrap/bootstrap.go`、`internal/app/app.go`）、`internal/{api,workflow,domain,db,storage,config,logging}`、`verification/tests/architecture/dag_test.go`、`.golangci.yml` 与统一 `Makefile`。
3. 日常与交付前直接执行统一验证入口：

```bash
make verify
```

#### Rust Workspace（`workspace-cli`）

1. 在空目录用用户级 `rust-project-engineering` 生成 6 Crate Cargo Workspace，再按需接入 `engineering-workspace`（纯 `Cargo.toml` 仓默认自动选用 `general`）：

```bash
R="$HOME/.agents/skills/rust-project-engineering"
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$R/scripts/init_rust_workspace.py" --target "$PWD" --name workspace-cli --prefix app --dry-run
python3 -I -B "$R/scripts/init_rust_workspace.py" --target "$PWD" --name workspace-cli --prefix app
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
```

2. 生成的根 `Cargo.toml` 自动包含 `[workspace.lints]` 与 `[workspace.metadata.engineering]` 声明：

```toml
[workspace]
resolver = "2"
members = ["crates/*"]

[workspace.metadata.engineering]
domain_crates = ["app-domain-core"]
domain_forbidden_deps = ["axum", "tokio", "rusqlite", "sqlx", "reqwest"]
unsafe_allowed_crates = []
forbid_panics_in_prod = true

[workspace.metadata.engineering.single_owner_deps]
rusqlite = ["app-db"]
sqlx = ["app-db"]

[workspace.metadata.engineering.allowed]
app-cli = ["app-api", "app-db", "app-workflow", "app-schemas"]
app-api = ["app-schemas", "app-workflow"]
app-workflow = ["app-domain-core", "app-schemas"]
app-domain-core = ["app-schemas"]
app-db = ["app-domain-core", "app-schemas"]
app-schemas = []
```

3. 运行离线静态 DAG 门禁与统一验证入口（零外部 Python 依赖）：

```bash
python3 -I -B "$HOME/.agents/skills/rust-project-engineering/scripts/check_workspace_dag.py" --root .
make verify
```

#### 前端应用（`web-app`）

1. 在含 `package.json` 的前端仓或全栈仓选装 `frontend-engineering`（必要时可同时选装 `ui-polish-system`）：

```bash
python3 -I -B /path/to/agent-rules/install.py --project /path/to/web-app --skill frontend-engineering --dry-run
python3 -I -B /path/to/agent-rules/install.py --project /path/to/web-app --skill frontend-engineering
```

2. 用附带的零依赖静态脚本检查 `types → utils → services/stores → hooks → components → pages` 单向依赖与零循环，并结合后端 API 契约同步更新类型定义：

```bash
node .agents/skills/frontend-engineering/scripts/check_dependencies.mjs --root . --src src
```

3. 端到端回归按 `frontend-engineering` 的 Playwright 分级矩阵执行：日常改动跑 L1（核心页面无报错与主路径）和 L2（关键交互、错误态与空态），发版前再执行授权的 L3 完整回归。

## 4. 新建项目与存量迁移

### 新建 Python 项目

首次用 [scaffold](../skills/python-project-scaffold/SKILL.md) 建新项目，Agent 会在首次写入前询问 Codex 模型和推理强度（COT 级别）。可以直接回复“采用推荐值”“沿用我的用户配置”或“自定义为模型名和强度”。选择项目配置时，生成骨架后再写本地 `.codex/config.toml` 并回读。选择继承时不生成该文件。已在需求中明确选择就不重复问。仅接入 Plan、已有项目和只预演不触发。下方手动脚本不提问，也不会设置模型。

在目标空仓启动 Codex，按自己的需求替换项目名、首条业务链和验收条件（脚手架规范与测试门禁由 Skill 自动生效，无需抄进指令）：

```text
用 $python-project-scaffold 建 orders（Python 3.12、CLI+SQLite），首条链为订单登记查询，先确认配置并预演。
```

**如何调整这条指令**

- 纯 HTTP 项目把 `CLI+SQLite` 换成 `仅 FastAPI 外部托管`，验证改为请求、响应与错误映射。
- 双入口项目改为 `CLI+FastAPI 共用 workflow`，补验两端一致性和单次写入。
- 需要安装布局时追加 `src 布局`。例如包名为 `orders` 时，装配位置为 `src/orders/bootstrap.py`，安装后使用 `python -m orders.cli.cli`。
- 如需指定数据库选型，直接写明 SQLite 或 PostgreSQL，Agent 会自动联动 `$python-db-engineering`。

**生成结果核对**　根布局 CLI 的默认实现为 `cli/cli.py`，另有空的 `cli/__init__.py`。不并设 `command.py`、`__main__.py` 等入口。需要装配时才创建单个 `bootstrap.py`，无装配需求时省略。生成脚本提供可运行的标签示例，真实业务由 Agent 或开发者按需求实现。

手动方式在空目录运行。每次先预览，检查差异后再执行对应写入行。工作区初始化需要已创建的项目。

```bash
KIT="$HOME/.agents/skills/python-project-scaffold"
W="$HOME/.agents/skills/engineering-workspace"
python3 -B "$KIT/scripts/init_project.py" --target "$PWD" --name orders --python 3.12 --layout root --features cli,workflow,sqlite --dry-run
python3 -B "$KIT/scripts/init_project.py" --target "$PWD" --name orders --python 3.12 --layout root --features cli,workflow,sqlite
python3 -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -B "$W/scripts/init_workspace.py" --target "$PWD"
```

按[入口规范](../skills/python-project-scaffold/references/entrypoints.md)替换两条 init_project 命令的 --features，始终选择 workflow 和至少一个业务入口。下表为根布局，src 安装后给模块名加上实际包名前缀。

| 特性 | 对外入口 |
|---|---|
| cli,workflow（默认） | python -m cli.cli |
| workflow,api | WSGI 宿主导入 api.router:application |
| workflow,fastapi | ASGI 宿主导入 api.app:app |
| cli,workflow,fastapi,server | 命令与 API 共享标签用例。另可用 uv run python -m api.server --port 8000 前台启动，Ctrl+C 退出 |
| cli,workflow,api | 命令加轻量 WSGI |

api 与 fastapi 互斥。server 只可追加到 FastAPI 组合。按需追加 sqlite 或 postgresql。选择数据库时使用相邻的数据库 Skill。替换示例逻辑和测试，验证首条真实业务链。

依赖可用时按生成项目的 README 安装并执行检查。以下命令用于尚未替换的根布局示例。纯 HTTP 跳过 cli.cli，执行产品测试检查请求与响应。

```bash
uv sync --group dev
uv run python -m cli.cli " demo "
uv run python -m unittest discover -s tests
uv run ruff format --check .
uv run ruff check .
```

新模板把 tests/test_architecture.py 作为默认产品门禁入口。unittest 或 pytest 任选其一。仅排障时单跑检查器。静态检测到测试文件不能证明执行成功。

### 存量项目单次会话对齐

已明确本次允许改动的单条业务链时，可直接用一句式指令启动；若想先评估风险，建议用下一节的三段式 `audit → plan → apply`。

```text
用 $python-project-alignment 审计、规划并迁移订单登记单条业务链，保留公开契约，遇冲突即停止汇报。
```

- **默认执行边界（由 Skill 自动守护）**：`audit` 仅只读盘点入口、依赖、数据写入与风格差异；`plan` 登记契约基线、验收与回退方案；`apply` 目标装配为单文件 `bootstrap.py`、核心 CLI 为 `cli/cli.py`，若改名影响公开命令、导入或部署契约则保留原路径并列出差异。

### 已有项目分三次执行

```text
$python-project-alignment audit 当前仓库，只读盘点订单登记链。列出入口、实际责任、调用者、依赖、数据写入、风格差异、风险与保留项。不要修改文件。
```

```text
$python-project-alignment plan 仅规划订单登记链，复用或建 plan/active/order-registration.md，写清现有契约、验收与回退。
```

```text
$python-project-alignment apply 仅执行已确认的订单登记链迁移。保留公开入口、退出码和数据契约。比对成功、失败与回读，异常时停止该步并保护并行修改。
```

audit 分开报告必须修复、建议调整、待确认的特例和无法静态验证的行为。重复回调和原样转发属于评审线索，确认事务、授权和适配价值后再决定。硬性边界违规继续阻断。

先核对 entrypoints、scripts、imports、callers 和 entry_write_overlap。管理命令沿用现有托管和标准库边界。对同一业务分别记录 CLI 输出与退出码、HTTP 契约、权限和失败回读，核实重复写入线索后再抽取共享用例。保留存量的服务导入串。

只接入协作规则时，可明确要求“仅盘点现有 AGENTS、Plan 与验证入口，预览缺失项，保留业务代码、依赖、配置和历史”。不要在存量仓运行空仓初始化。只读盘点命令为 `python3 -I -B "$HOME/.agents/skills/python-project-alignment/scripts/audit.py" --target "$PWD"`，仅 audit 是脚本，plan 和 apply 是交给 Skill 的工作模式。对齐期间先记录旧有诊断，新增文件须通过，修改文件不得增加问题。完整声明角色、公开面和允许表后才加 `--check`。

### 仅增加本地工程协作

```text
用 $engineering-workspace 仅补当前仓 Plan 工作区，先预览冲突，保留 AGENTS.md、Git 策略、原计划、业务代码与测试。
```

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD"
python3 -I -B plan/tools/check.py
```

首次安装需有 README.md、AGENTS.md、pyproject.toml、go.mod、Cargo.toml、package.json 或 Makefile。Go/Rust/前端/多语言项目可加 `--profile general` 仅安装 `plan` 与 `session`（纯 `go.mod`/`Cargo.toml` 仓默认自动选用 `general`）。检查版本、来源、add、keep、update、move、conflict、protected 和 missing。仅接入工作区时只写 plan。保留原根文件、产品测试与 Git 策略，另查 plan 是否已本地排除。无清单且存在不一致的同名文件时先备份比对。已有项目显式运行 pytest tests，单独选择 plan/tests。新模板已设置 pytest 的 testpaths。

普通模板带 dependency-check，从根执行 `python3 -I -B plan/tools/inspect_project.py --target .` 盘点（若系统 `python3` 低于项目 `requires-python`，改用项目 `.venv/bin/python`），核对实际源码范围、角色、公开面和依赖后再加 --check。空扫描、未配规则均不能作为门禁通过。

### 同步最新规则到已有项目

先在规则仓根目录按[安装说明](../README.md#一条命令安装或更新)预览并更新用户级 Skill。再在每个目标项目根目录分别启动新会话。若项目没有 `plan/tools/workspace.py`，先核实是否已接入，首次接入见[仅增加本地工程协作](#仅增加本地工程协作)。

```text
用 $engineering-workspace 预览升级受管工作区并增量同步 AGENTS.md 通用规则，保留业务源码、入口与历史。
```

- **执行边界**：先运行 `status`、`check` 与 `upgrade --dry-run`，若全部为 `keep` 则跳过工作区写入；需升级时先在独立副本验证迁移与回退，不重跑空仓生成器，也不改写产品源码与历史收据。

例如，同版 Skill 更新了入口模板，项目工作区仍可能全部显示 `keep`。这只说明受管文件与清单无需升级。根 `AGENTS.md` 需要单独比对，已有源码和产品架构测试的迁移按[存量对齐](#存量项目单次会话对齐)处理。

### 本地维护和升级

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B plan/tools/workspace.py status
python3 -I -B plan/tools/workspace.py check
python3 -I -B plan/tools/workspace.py upgrade --dry-run
python3 -I -B plan/tools/workspace.py repair --dry-run
python3 -I -B plan/tools/workspace.py export --target /独立空目录 --dry-run
```

status 查看版本和摘要偏差，check 另核对导航。两者无须联网或安装 Skill。写操作检查来源与预览，核对回退原件后去掉 --dry-run。repair 只补同版本清单中缺失的工具，保留手改文件。export 只生成空白 plan。默认来源为用户级 `engineering-workspace`，可信离线目录可用 `--kit` 指定。版本路径和中断恢复按[工作区维护](../skills/engineering-workspace/references/workspace.md)执行。禁止手改版本号或删除迁移日志。

## 5. 验证与留存

任务分级和验证等级独立选择。执行前写明验证级别、风险、已有证据、待补项和排除范围。

| 等级 | 适用情况 | 例子 |
|---|---|---|
| L0 | 文档或规则变化 | 路径、引用、差异、收据与命令核查 |
| L1 | 可独立验证的实现 | 受影响的单测、组件、类型或依赖检查 |
| L2 | 工程、写入、迁移和任务状态 | 隔离夹具，核对成功、典型失败、实际产物和回滚 |
| L3 | 已明确授权的专项 | 先定义平台、输入、轮次、指标和停止条件 |

按失效点选测。同一候选、输入、环境和断言已覆盖时引用原证据。脚本路径、配置或输入变化要重新判断。区分实测、复用、枚举、跳过、失败和未执行。失败覆盖当前收据。先定位首因，修复后只重验受影响范围。

运行结束等待子进程退出，仅回收有归属标记的本轮工作区。正式交付、回退材料、受保护的模型、原件、用户工程、成品、历史原库和共享归档不按大小清理。业务测试随业务实现维护。

## 6. 换机器与新克隆

1. 先读已提交的 README、AGENTS.md、源码和正式文档，核对当前提交、未提交差异、所选 Python 和工具版本。只对明确可信的本地脚本执行命令。
2. 新工作区只需要通用模板、必要的项目规则和选定工具。不要复制其他项目的 plan/active、areas、archive、收据、临时区、模型、凭据、信任或发布授权。
3. 在新机器克隆或复制已审阅的规则仓库，在仓库根目录先执行 `python3 -I -B install.py --dry-run`，再用 `python3 -I -B install.py` 安装。新开会话核对发现范围。切回目标项目，按第 4 节检查工作区或补缺。
4. 离线分发可在来源机设 `W="$HOME/.agents/skills/engineering-workspace"`，再运行 `python3 -I -B "$W/scripts/init_workspace.py" --target /空目录 --export --dry-run`。核对后去掉 --dry-run，仅将导出目录里的 plan 复制至无同名冲突的目标根。运行只读 list、check 并检查普通产品入口。生成后无需访问 Skill。已有同名目录时按第 4 节补缺。
5. 同项目私有备份另存 manifest.json，含 project、source 和 files。files 是 plan、tests、verification 下经过审阅的相对文件名到 SHA-256 的映射，不含工具、受管模板和生成清单。独立保管清单摘要。先隔离试恢复再合入，避免把空索引覆盖到真实任务上。缺原始私有文件时不能重建历史或项目专属 runner。

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --backup /已审阅备份 --project 项目标识 --source 来源 --sha256 清单摘要 --dry-run
```

在隔离位置确认备份身份、来源、冲突和历史内容后再移除预览参数。恢复历史先核对[备份格式](../skills/engineering-workspace/references/workspace.md)。未经核实的归档不能直接覆盖项目。

## 7. 目录与迁移范围

| 目标 | 职责与复制边界 |
|---|---|
| `plan/tools/`、`plan/tests/` | Session 显式读取、计划只读检查及其测试，从同版本模板生成 |
| `plan/templates/`、`plan/docs/` | 空任务、能力、归档模板及项目本地约束 |
| `plan/verification/` | 工程协作验收指南与项目自己的结果。按需另设专项探针 |
| `tests/` | 项目产品测试。项目专属验收器按实际情况独立维护 |
| 各 Skill 内的 `tests/` | 在所属 Skill 验证脚手架、迁移、架构规则和工作区恢复 |
| `engineering-workspace/assets/workspace/` | 只分发空白规则与必要工具。项目数据与历史单独管理 |

### 迁移后如何选取要复制的内容

| 场景 | 复制或生成什么 | 不带入目标的内容 |
|---|---|---|
| 同机新项目 | 调用 `$python-project-scaffold`，选项目类型和首条用例，由它先预览再生成 | 参考仓库的整个 plan、业务历史、个人配置 |
| 已有仓库只补协作文件 | 明确要求 scaffold 使用 workspace 模式，仅补缺失的协作模板与工具 | 业务代码、原依赖、已有任务和定制规则 |
| 存量项目统一实现 | 使用 `$python-project-alignment`，共享 scaffold 的只读检查器 | 一次性全仓覆盖或批量重命名 |
| 新机器 | 获取可信的规则仓库并执行安装器。项目专属文件从各自备份恢复 | 失效软链接、凭据、信任配置与旧库绝对路径 |
| 离线手动分发 | 从已验证的同版模板导出空白工作区，核对清单并在目标根增量合并 | 未渲染占位符、其他仓库的 areas、archive、reports、work |

## 入口变更验收

在规则仓库根目录使用有开发依赖的 Python。生成器测试需要回环临时端口、Uvicorn、FastAPI、httpx、uv、pytest、setuptools、wheel 和 Ruff。按改动选用下面的场景。安装器的 stdout 为单个 JSON 操作计划，备份和诊断在 stderr。解析参数或前置检查失败时可能没有 JSON。以退出码 0、实际摘要和再次预览 keep 确认写入。

```bash
python3 -B skills/python-project-scaffold/tests/check.py scaffold
python3 -B skills/python-project-alignment/tests/alignment.py
python3 -B skills/python-project-scaffold/tests/order_sample.py
python3 -I -B -m unittest discover -s tests -v
```

## 0.8.0 使用与迁移

版本判断以导出的受管集合、字节和能力契约为准。只改手册、references 或新项目的可编辑说明且受管内容不变，无需升级现有工作区。用户安装按内容指纹判断更新。受管模板、工具、测试或分发到本地的检查器变化，先固定旧清单，同步更新 `engineering-workspace`、`python-project-scaffold` 与 `python-project-alignment` 三方 `assets/VERSION`，验证旧版升级和回退。项目实际采用的版本只读 `plan/workspace.json`。

1. **正交拆分与通用基线**：`0.8.0` 将跨语言 `plan/session` 工作区宿主拆出为独立用户级 Skill **`engineering-workspace`**，集中维护[资源生命周期](../skills/engineering-workspace/references/resource-lifecycle.md)、[公开契约与历史](../skills/engineering-workspace/references/contracts-and-migrations.md)、[定向验证](../skills/engineering-workspace/references/verification.md)、[可观测性](../skills/engineering-workspace/references/observability.md)及[安全基线](../skills/engineering-workspace/references/security-baseline.md)。长期架构取舍记入仓内 `docs/adr/`，临时协作留在本地 `plan/areas/`。
2. **Go / Rust 升格用户级与去遮蔽**：`go-project-engineering` 与 `rust-project-engineering` 从 `project-skills/` 升格至 `skills/`，各保留单 Skill 并内置 `init / audit / develop` 三模式及纯标准库初始化脚本（`init_go_project.py`、`init_rust_workspace.py`）。此前通过 `--project` 在项目 `.agents/skills/` 安装过这两项的旧仓库，升级用户级 Skill 后请移除项目内旧副本以避免遮蔽；`install.py` 对旧 `.agents/.agent-rules.json` 保持兼容并在 stderr 提示。
3. **Python 架构检查与工作区卫生**：`python-project-scaffold` 聚焦 Python 骨架与 `inspect_project.py`（`logging`/`ai_pipeline`/`ai_model`/`sdk_entry`、`public` 通配、`single_owner_imports`、`isolated_packages`）；`audit.py` 提供 `.agents/` 遮蔽与 `.codex/` 串味只读检查。
4. **任务拆分与会话续接**：相同目标和验收条件沿用一页。独立验收或回退边界再拆父子页，唯一检查点链接真实阶段，等待项写解除条件；原页超过 500 行评估拆分，不自动截断。并行编辑先重读，无历史先核实代码，歧义先列候选。
5. **升级窗口与维护验收**：当前仅已登记的 `0.7.0` 可直接升级至 `0.8.0`（旧 `0.7.0` 项目的 `plan/tools/workspace.py` 可经 `python-project-scaffold/scripts/init_workspace.py` 薄转发桩直接平滑升级至 `0.8.0`，升级后自动切换指向 `engineering-workspace`），更早版本依[可信旧版路径](../skills/engineering-workspace/references/workspace.md)。升级前备份清单与受管原件，在独立副本验证 `status`、`upgrade --dry-run`、`upgrade`、`check`、二次预演及回退。规则仓维护者从根运行 `python3 -I -B -m unittest discover -s tests -v`，按影响分别执行 `skills/engineering-workspace/tests/check.py workspace`、`skills/engineering-workspace/tests/upgrade.py /已冻结0.7.0导出`、`skills/python-project-scaffold/tests/{check.py scaffold,boundaries.py,order_sample.py,skills.py}` 与 `skills/python-project-alignment/tests/alignment.py`。不要从真实工程复制任务、收据或数据作为分发夹具。
