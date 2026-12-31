# 多语言实战指南（Python / Go / Rust / 前端与专项）

[中文首页](../README.md) · [English](../README.en.md) · [协作总手册](engineering-workspace-rules.md) · **多语言实战指南（本文）** · [维护与 1.0.0 迁移](maintenance-and-migration.md)

本指南演示如何在四大技术栈中落地同一套 **DDD 领域边界 + 单向 DAG + 单一装配 + 唯一写入所有权** 规范。文中项目名（`orders`、`notes-service`、`workspace-cli`、`web-app`）均为通用合成示例。

---

## Python 项目

统一使用用户级对称 Skill [python-project-engineering](../skills/python-project-engineering/SKILL.md)（内建严格互斥模式：`init`、`audit`、`plan`、`apply`、`db`、`develop`）。

### 新建 Python 项目

首次在空仓运行 `init` 模式时，Agent 会在首次写入前询问 Codex 模型和推理强度（可选择推荐值写入 `.codex/config.toml`、沿用用户配置或自定义）。直接运行脚本保持非交互。

```text
用 $python-project-engineering init 建 orders（Python 3.12、CLI+SQLite），首条链为订单登记查询，先确认配置并预演。
```

- 纯 HTTP 项目把 `CLI+SQLite` 换成 `仅 FastAPI 外部托管`，验证请求、响应与错误映射。
- 双入口项目改为 `CLI+FastAPI 共用 workflow`，补验两端一致性和单次写入。
- 需要安装布局时追加 `src 布局`（装配位置为 `src/orders/bootstrap.py`，执行 `python -m orders.cli.cli`）。
- 指定 `sqlite` 或 `postgresql` 时直接从本 Skill 内置 `assets/db/` 生成样例，无需额外数据库 Skill。

**手动初始化与入口组合**（完整规范见[执行入口](../skills/python-project-engineering/references/entrypoints.md)）：

```bash
P="$HOME/.agents/skills/python-project-engineering"
W="$HOME/.agents/skills/engineering-workspace"
python3 -B "$P/scripts/init_project.py" --target "$PWD" --name orders --python 3.12 --layout root --features cli,workflow,sqlite --dry-run
python3 -B "$P/scripts/init_project.py" --target "$PWD" --name orders --python 3.12 --layout root --features cli,workflow,sqlite
python3 -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -B "$W/scripts/init_workspace.py" --target "$PWD"
```

| `--features` 组合 | 对外入口 | 说明 |
|---|---|---|
| `cli,workflow`（默认） | `python -m cli.cli` | 单文件 `cli/cli.py`（`main(argv)`），无装配需求可省略 `bootstrap.py` |
| `workflow,api` | WSGI `api.router:application` | 轻量 WSGI，无 CLI |
| `workflow,fastapi` | ASGI `api.app:app` | 外部 ASGI 托管（`api` 与 `fastapi` 互斥） |
| `cli,workflow,fastapi,server` | CLI + ASGI + `python -m api.server` | `server` 仅可追加给 `fastapi`；可选追加 `sqlite` 或 `postgresql` |

依赖就绪后运行默认产品验证（生成的 `pyproject.toml` 已含 `[tool.ruff]`、`[tool.mypy]` 与 `[tool.pyright]` 基线，`src` 布局自动带 `extraPaths = ["src"]`；根目录已生成统一 `Makefile`，`tests/test_architecture.py` 已内置架构门禁）：

```bash
uv sync --group dev
uv run python -m cli.cli " demo "
make verify
```

### 日常新增与第二条业务链

通用 DDD 与数据库设计见[通用代码设计](../skills/engineering-workspace/references/code-design.md)与[通用数据库设计](../skills/engineering-workspace/references/database-design.md)，Python 惯用法与归属规则见[Python 分层](../skills/python-project-engineering/references/architecture.md)、[领域边界](../skills/python-project-engineering/references/module-boundaries.md)、[编码风格](../skills/python-project-engineering/references/coding-style.md)和[Python 数据库适配](../skills/python-project-engineering/references/db-python.md)。

**进阶 `[tool.engineering]` 配置示例（`pyproject.toml`）**：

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

- **新增第二条领域链**（合成三轮回归见 [订单夹具](../skills/python-project-engineering/tests/fixtures/orders/)）：

```text
在 orders 新增履约能力：由 workflow 协调订单与发货，履约只写本域表，保留旧入口并验回读与回滚。
```

- **新增命令复用既有 workflow**：

```text
给现有 CLI 增加按订单号查询命令，复用 HTTP 已有 workflow 用例、只读不写，验帮助、参数错与两端一致。
```

### 存量项目对齐

未指明模式时默认只做只读 `audit`，严禁在存量仓运行 `init_project.py`。

- **推荐三段式（高风险变更先审计再授权）**：

```text
$python-project-engineering audit 当前仓库，只读盘点订单登记链。列出入口、责任、调用者、依赖、数据写入、风格差异与风险，不改文件。
```

```text
$python-project-engineering plan 仅规划订单登记链，复用或建 plan/active/order-registration.md，写清契约、验收与回退。
```

```text
$python-project-engineering apply 仅执行已确认的订单登记链迁移。保留公开入口、退出码与契约，比对回读，异常即停止该步。
```

- **明确授权单条业务链时的单次会话对齐**：

```text
用 $python-project-engineering 审计、规划并迁移订单登记单条业务链，保留公开契约，遇冲突即停止汇报。
```

- **只读盘点脚本与完整 PostgreSQL 布局静态校验**：

```bash
python3 -I -B "$HOME/.agents/skills/python-project-engineering/scripts/audit.py" --target "$PWD"
# 仅完整 SQLAlchemy + Psycopg 仓储布局按需执行：
python3 -I -B "$HOME/.agents/skills/python-project-engineering/scripts/validate_db_module.py" --project-root . --schema-source auto
```

---

## Go 项目

使用用户级对称 Skill [go-project-engineering](../skills/go-project-engineering/SKILL.md)（内建 `init`、`audit`、`develop` 三模式），规范见[Go 架构](../skills/go-project-engineering/references/architecture.md)、[Go 代码设计](../skills/go-project-engineering/references/code-design.md)与[Go 数据库适配](../skills/go-project-engineering/references/storage-and-db.md)。

1. **空仓初始化并接入 Plan 工作区**（纯 `go.mod` 仓默认自动选用 `--profile general`，省略 Python 检查器；需要 HTTP 服务骨架追加 `--with-http`）：

```bash
G="$HOME/.agents/skills/go-project-engineering"
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$G/scripts/init_go_project.py" --target "$PWD" --module example.com/notes-service --name notes --dry-run
python3 -I -B "$G/scripts/init_go_project.py" --target "$PWD" --module example.com/notes-service --name notes
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
```

2. **生成骨架与核心红线**：
   - 四单文件入口收敛：`cmd/notes/main.go`、`internal/cli/command.go`、`internal/bootstrap/bootstrap.go`、`internal/app/app.go`。
   - 完整分层：`internal/api/{router,handler,request,response,middleware}`、`internal/workflow`（消费者侧小 `interface`）、`internal/domain`（零网络/DB 依赖）、`internal/{db,storage,config,logging}`（数据库驱动仅限 `internal/db` 单点导入）。
   - 自带 `verification/tests/architecture/dag_test.go`（子包 + 顶层领域双级 DAG 门禁）、`.golangci.yml` 与统一 `Makefile`（`lint` 含 `go vet` 与可选 `golangci-lint` / `govulncheck ./...`）。
3. **日常与交付前验证**：

```bash
make verify
```

---

## Rust 项目

使用用户级对称 Skill [rust-project-engineering](../skills/rust-project-engineering/SKILL.md)（内建 `init`、`audit`、`develop` 三模式），规范见[Rust 架构](../skills/rust-project-engineering/references/architecture.md)、[Rust 代码设计](../skills/rust-project-engineering/references/code-design.md)与[Rust 数据库适配](../skills/rust-project-engineering/references/storage-and-db.md)。

1. **空仓初始化 6-Crate Workspace 并接入 Plan 工作区**（纯 `Cargo.toml` 仓默认自动选用 `general`；同步生成固定 `stable` + `rustfmt`/`clippy` 组件的 `rust-toolchain.toml`、`rustfmt.toml`、`deny.toml` 与统一 `Makefile`）：

```bash
R="$HOME/.agents/skills/rust-project-engineering"
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$R/scripts/init_rust_workspace.py" --target "$PWD" --name workspace-cli --prefix app --dry-run
python3 -I -B "$R/scripts/init_rust_workspace.py" --target "$PWD" --name workspace-cli --prefix app
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
```

2. **根 `Cargo.toml` 静态架构声明示例**：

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

3. **离线 DAG 门禁与统一验证**（零外部 Python 依赖）：

```bash
python3 -I -B "$HOME/.agents/skills/rust-project-engineering/scripts/check_workspace_dag.py" --root .
make verify
```

---

## 前端与项目专项

以下 4 项按项目业务或交付需求显式安装到目标仓 `.agents/skills/`（先 `--dry-run` 预览，未选项保持原样）：

```bash
python3 -I -B /path/to/agent-rules/install.py --project /path/to/web-app --skill frontend-engineering --dry-run
python3 -I -B /path/to/agent-rules/install.py --project /path/to/web-app --skill frontend-engineering
```

- **前端工程（[frontend-engineering](../project-skills/frontend-engineering/SKILL.md)）**：检查 `types → utils → services/stores → hooks → components → pages` 单向依赖与零循环；`tsconfig.json` 保持 `strict: true` 对齐编辑器 TS LSP 与 `tsc --noEmit`，格式化沿用既有 Prettier/Biome；并结合 Playwright L1（核心页面无报错）/ L2（关键交互、错误态与空态）/ L3（发版前授权全量回归）：
  ```bash
  node .agents/skills/frontend-engineering/scripts/check_dependencies.mjs --root . --src src
  ```
- **模型推理（[ai-model-inference](../project-skills/ai-model-inference/SKILL.md)）**：推理契约、多后端隔离与真实设备核验原则跨语言通用；匹配的 Python 布局可运行：
  ```bash
  python3 -I -B .agents/skills/ai-model-inference/scripts/validate_model_module.py --project-root . --model-dir ai/model --forbid-imports torch,torchvision
  ```
- **界面打磨（[ui-polish-system](../project-skills/ui-polish-system/SKILL.md)）**：页面级视觉层次、响应式与设计系统评审。
- **Linux 冻结打包（[pyinstaller-packaging](../project-skills/pyinstaller-packaging/SKILL.md)）**：PyInstaller spec、宿主动态库、ABI 与冻结启动验收。
