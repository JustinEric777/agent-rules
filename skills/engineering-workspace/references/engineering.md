# 跨语言协作与交付清单

本清单适用于所有接入 `engineering-workspace` 的项目（Python、Go、Rust、前端或多语言仓），与具体语言实现解耦。

## 一、任务判级与知识分层

| 级别 | 判定条件 | 维护动作 |
|---|---|---|
| **T1** | 当轮可闭环的局部修改 | 直接交付与验收，仅改变已有任务状态时原位更新检查点 |
| **T2** | 独立验收、跨模块或跨会话（满足其一） | 从 `plan/README.md` 查重，复用或创建 `plan/active/<kebab-case>.md`，登记一次 |
| **T3** | 数据迁移、分阶段交付或不可逆操作 | 补充前置依赖、授权范围、停止条件与可验证回退方案 |

- **仓内纳入 Git**：根 `AGENTS.md`（入口、边界与门禁）、`docs/`（稳定事实）、`docs/adr/NNNN-<topic>.md`（不可逆架构/协议/存储决策）。
- **本地不入库**：`plan/active/`（活跃任务与唯一检查点）、`plan/areas/`（模块协作台账）、`plan/archive/`（结项索引）、`plan/verification/`（协作验证收据）。
- **显式续接**：没有自动注入 Hook；换会话时显式读 `plan/README.md` 与对应检查点，历史记录不授予写操作权限。

## 二、跨语言统一顶层命令契约

推荐所有仓库在根 `Makefile` 或 `justfile` 暴露统一顶层目标，降低多语言切换成本：

| 目标 | 语义 |
|---|---|
| `fmt` | 格式化检查（`ruff format --check` / `gofmt -l` / `cargo fmt --check`） |
| `lint` | 静态 lint 与安全/依赖审计（`ruff check` / `golangci-lint` / `cargo clippy` + `cargo deny`） |
| `test` | 单元与集成测试（`unittest`/`pytest` / `go test ./...` / `cargo test --workspace`） |
| `arch` | 单向 DAG 与边界门禁（`inspect_project.py` / `dag_test.go` / `check_workspace_dag.py` / `check_dependencies.mjs`） |
| `verify` | 串联 `fmt`、`lint`、`test`、`arch` 作为交付前统一检查入口 |

- **LSP 与 CLI 门禁边界**：当 IDE 或 Agent 宿主提供 LSP（`pyright`/`basedpyright`、`gopls`、`rust-analyzer`、`vtsls`）时，重构改签名与存量审计优先使用 LSP 查定义、引用与实时诊断；但 LSP 诊断不能替代可复现证据，交付验收一律以 `make verify` 等无状态确定性 CLI 实跑为准，且不在项目构建或 CI 脚本中管理 LSP 进程。

## 三、交付前核对

1. 按真实工作树差异核对目标、公开契约、有效证据与未覆盖范围；旧成功若输入或代码变化仅作基线，不冒充实测。
2. 仅在范围、决定、阶段、阻塞或证据变化时更新任务页唯一检查点；只读分析与纯评审不产生文件写入。
3. 核对相关基线：[分层总览](architecture.md)、[通用代码设计](code-design.md)、[通用数据库设计](database-design.md)、[资源生命周期](resource-lifecycle.md)、[公开契约与迁移](contracts-and-migrations.md)、[定向验证](verification.md)、[可观测性](observability.md)、[安全基线](security-baseline.md)与[本地工作区](workspace.md)。
