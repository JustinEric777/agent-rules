# Rust 工程架构与三语言同构规范

> **按需查阅**：标准 Cargo Workspace 目录布局（§1）· Python/Go/Rust 三语言同构对照（§2）· `[workspace.metadata.engineering]` 架构门禁声明（§3）· 测试分层与构建纪律（§4）。

本规范与 Python、Go 共享同一套 **DDD 领域边界 + 单向 DAG** 分层心智模型，同时充分利用 Rust 的 Cargo Workspace 与类型系统将架构约束前移至编译期。具体抽象与设计模式取舍见[领域与代码设计](code-design.md)。

## 1. 标准 Cargo Workspace 目录布局

```text
<project-root>/
├── Cargo.toml                     # Workspace 根：集中管理 workspace.dependencies 与 workspace.lints
├── rust-toolchain.toml            # 固定 Rust 工具链版本
├── rustfmt.toml                   # 统一格式与 StdExternalCrate 三段导入分组
├── deny.toml                      # cargo-deny：漏洞、许可证、重复依赖与禁用包门禁
├── crates/
│   ├── app-cli/                   # 唯一二进制入口 crate
│   │   └── src/
│   │       ├── main.rs            # 极薄入口，仅转交 cli
│   │       ├── cli.rs             # 参数解析（clap derive）、子命令分发与退出码
│   │       ├── bootstrap.rs       # 唯一组合根，装配具体适配器并注入 workflow 端口
│   │       └── app.rs             # 生命周期管理（HTTP/Worker/UDS 启动与信号优雅排空）
│   ├── app-api/                   # HTTP/UDS 协议层（axum + tower，与 Python/Go 同构单数子模块）
│   │   └── src/
│   │       ├── router.rs          # 路由总装
│   │       ├── server.rs          # 中间件、监听与优雅关闭
│   │       ├── handler/           # 按业务拆文件（零 SQL、零业务算法）
│   │       ├── request/           # 与 handler 同维度拆分（#[serde(deny_unknown_fields)]）
│   │       ├── response/          # 统一响应信封与 IntoResponse 错误映射
│   │       └── middleware/        # 鉴权、tracing 请求 ID、压缩、tower 并发限流
│   ├── app-workflow/              # 用例编排：ports.rs（Trait 端口）+ services/ + stages/
│   ├── app-worker/                # 后台任务领取、租约心跳与取消（CancellationToken）
│   ├── app-domain-<name>/         # 纯 DDD 领域与数值算法（零 tokio/axum/sqlx/rusqlite/reqwest）
│   ├── app-native/                # C/C++/FFI/OpenCV/LibRaw 安全封装（全仓唯一允许 unsafe）
│   ├── app-db/                    # 唯一允许依赖 rusqlite/sqlx 的持久层（migrations/model/repository）
│   ├── app-store/                 # 本地/NAS 受限存储（cap-std 无软链逃逸 + 原子发布）
│   ├── app-engine/                # 外部推理/AIHub UDS 或 ORT 客户端与并发槽
│   ├── app-config/                # 强类型配置（serde deny_unknown_fields，启动全量校验）
│   └── app-schemas/               # 跨层不可变 DTO 与领域错误枚举（零 IO 依赖）
├── verification/                  # L2/L3 跨进程、集成、架构与 E2E 验收
├── frontend/                      # 如含前端，复用 frontend-engineering Skill
└── plan/                          # 语言无关 Plan/Session 工作区（--profile general）
```

> 极小型单一 CLI 工具可先以单 crate 同构模块起步，出现独立持久化、HTTP 服务或多领域时再按上表拆分为 Workspace Crates。

## 2. Python / Go / Rust 三语言同构对照

| 职责层 | Python | Go | Rust |
|---|---|---|---|
| **程序入口 & CLI** | `cli/cli.py` | `cmd/<app>/main.go` + `internal/cli/command.go` | `crates/app-cli/src/{main,cli}.rs` |
| **唯一组合根** | `bootstrap.py` | `internal/bootstrap/bootstrap.go` | `crates/app-cli/src/bootstrap.rs` |
| **生命周期** | `api/app.py` (`lifespan`) | `internal/app/app.go` | `crates/app-cli/src/app.rs` |
| **HTTP 协议层** | `api/{router,handler,request,response,middleware}` | `internal/api/{...}` | `crates/app-api/src/{...}` |
| **编排与端口** | `workflow/{ports.py,services/,stages/}` | `internal/workflow/`（消费者侧小接口） | `crates/app-workflow/src/{ports.rs,services/,stages/}` |
| **纯领域与算法** | 独立业务包（零 Web/DB/AI 运行时） | `internal/<domain>/`（零 Web/DB/推理客户端） | `crates/app-domain-*/`（零 `tokio`/`axum`/`sqlx`） |
| **原生 FFI 边界** | 底层解码封装模块 | `internal/native/` | `crates/app-native/`（唯一 `unsafe` 边界） |
| **单点持久层** | `db/`（单点 `sqlite3`） | `internal/db/`（单点 `go-sqlite3`） | `crates/app-db/`（单点 `rusqlite`/`sqlx`） |

## 3. 架构门禁声明（`[workspace.metadata.engineering]`）

在根 `Cargo.toml` 登记单向依赖白名单、领域禁用运行时、单点驱动与 `unsafe` 边界，由 [check_workspace_dag.py](../scripts/check_workspace_dag.py) 离线校验：

```toml
[workspace.metadata.engineering]
domain_crates = ["app-domain-core"]
domain_forbidden_deps = ["axum", "tokio", "sqlx", "rusqlite", "reqwest", "ort"]
unsafe_allowed_crates = ["app-native"]
forbid_panics_in_prod = true

[workspace.metadata.engineering.single_owner_deps]
rusqlite = ["app-db"]
sqlx = ["app-db"]

[workspace.metadata.engineering.allowed]
app-cli = ["app-api", "app-config", "app-db", "app-engine", "app-schemas", "app-store", "app-worker", "app-workflow"]
app-api = ["app-config", "app-schemas", "app-workflow"]
app-worker = ["app-schemas", "app-workflow"]
app-workflow = ["app-config", "app-domain-core", "app-schemas"]
app-domain-core = ["app-schemas"]
app-native = ["app-schemas"]
app-db = ["app-config", "app-domain-core", "app-schemas"]
app-store = ["app-config", "app-schemas"]
app-engine = ["app-config", "app-schemas"]
app-config = ["app-schemas"]
app-schemas = []
```

## 4. 测试分层与构建纪律

- **L1 单元测试**：遵循 Rust 惯例写在同文件 `#[cfg(test)] mod tests`，编译生产二进制时自动剔除；算法与编解码器优先补充 `proptest` 属性测试与黄金快照测试。
- **L2/L3 集成与架构门禁**：放在 crate 级 `tests/` 与根 `verification/`；构建临时目录与测试数据统一放在仓外 `/tmp` 私有目录，CI 固定使用 `cargo test --workspace --locked`。
