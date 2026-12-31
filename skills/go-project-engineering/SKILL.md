---
name: go-project-engineering
description: "Go 后端与 CLI 空仓 init、只读 audit、四单文件入口、双级 DAG 门禁与存储适配时使用。纯文案或纯前端修改不触发。"
license: MIT
---

# Go 工程架构、初始化与质量门禁

先读目标仓 `AGENTS.md`、`go.mod` 与 `Makefile`。**按本次任务按需读取参考文档，不一次性全读：**

| 本次任务 | 仅需读取 |
|---|---|
| `init`（空仓初始化） | 直接预览运行 `scripts/init_go_project.py`；按需查 [golangci.yaml](assets/golangci.yaml) / [Makefile.in](assets/Makefile.in) |
| `audit` / 分层与 DAG 门禁 | [架构与门禁规范](references/architecture.md) · [dag_test.go](assets/dag_test.go) |
| DDD、接口抽象与模式评审 | [Go 代码设计](references/code-design.md)（通用决策树见同级 `engineering-workspace`） |
| 数据库驱动、事务与迁移 | [Go 存储适配](references/storage-and-db.md)（通用原则见同级 `engineering-workspace`） |

## 三模式与核心红线

1. **`init`（空仓）**：`python3 -I -B <本Skill>/scripts/init_go_project.py --target "$PWD" --module example.com/notes-service --name notes --dry-run`（需 HTTP 加 `--with-http`），核对后去掉 `--dry-run`。需要 Plan 工作区时调用同级 `engineering-workspace/scripts/init_workspace.py --target "$PWD" --profile general --dry-run`。
2. **`audit`（存量只读）**：运行 `go list -json ./...` 对照 `dag_test.go` 盘点入口散落、包环、顶层领域环、`domain` 外部污染与 DB 多点直连，不修改源码。
3. **四单文件收敛与同构 API**：`cmd/<app>/main.go`、`internal/cli/command.go`、`internal/bootstrap/bootstrap.go`、`internal/app/app.go` 各保留唯一生产 `.go` 文件；`internal/api/` 维护 `router.go`/`server.go` 及单数子包 `handler`/`request`/`response`/`middleware`，协议层不直连 `db`/`storage`。
4. **消费者侧接口与原生隔离**：`internal/workflow` 在消费者侧定义最小接口解耦适配器；C/CGO/OpenCV 原生桥接下沉至 `internal/native/`，禁止放进领域包倒挂；数据库驱动仅限 `internal/db` 单点导入。
5. **测试与门禁**：L1 单测用同包 `*_test.go`，L2/L3 集成与架构门禁放 `verification/tests/`；交付前执行 `make verify`（含 `gofmt`、`go vet`、可选 `golangci-lint`/`govulncheck`、`go test ./...` 与双级 DAG）；构建临时区放仓外 `/tmp`。
