---
name: go-project-engineering
description: "用于 Go 后端与 CLI 工程的空仓初始化（init）、存量架构只读审计（audit）与日常开发评审（develop），统一 DDD 领域边界、四单文件入口收敛、双级单向 DAG 门禁、合理化抽象、数据库事务边界及原生 CGO 隔离。普通文案或纯前端修改无需触发。"
license: MIT
---

# Go 工程架构、初始化与质量门禁

先读目标仓库的 `AGENTS.md`、`go.mod`、`Makefile`、架构说明和现有测试，再按[架构与门禁规范](references/architecture.md)、[领域与代码设计](references/code-design.md)和[存储与数据库规范](references/storage-and-db.md)实施。跨语言基线（可观测性、安全、契约、验证与 Plan 工作区）复用同级 `engineering-workspace`。

## 三种工作模式（单 Skill 内建）

1. **`init`（空仓初始化）**：仅在空目录运行标准库脚本 `python3 -I -B <本Skill>/scripts/init_go_project.py --target "$PWD" --module example.com/notes-service --name notes --dry-run`，预览后去掉 `--dry-run` 生成 `go.mod`、四单文件入口、`internal/` 分层骨架、`verification/tests/architecture/dag_test.go`、`.golangci.yml`、`Makefile` 与 `AGENTS.md`（需要 HTTP 服务骨架时追加 `--with-http`）。需要本地 Plan/Session 协作时，随后调用同级 `engineering-workspace/scripts/init_workspace.py --target "$PWD" --profile general --dry-run`（不复制 `plan/` 模板）。
2. **`audit`（存量只读审计）**：不修改源码，运行 `go list -json ./...` 结合 `dag_test.go` 规则盘点入口散落、包循环、顶层领域环、`domain` 外部驱动污染与数据库多点直连，输出硬错误、建议项与保留契约清单。
3. **`develop`（日常开发与评审）**：遵循下方 6 条核心架构红线增量实施，改动后运行 `go test ./...`、`gofmt`、`go vet ./...` 与 `golangci-lint run`。

## 六条核心架构红线

1. **DDD 领域归属与四单文件入口收敛**：同一业务规则与写入路径归唯一领域拥有，跨域由 `workflow` 编排且禁止穿表。`cmd/<app>/main.go` 仅转交 `internal/cli/command.go`；`internal/bootstrap/bootstrap.go` 独占依赖装配；`internal/app/app.go` 独占服务生命周期（API、Worker、Socket 与优雅关闭）。每目录保持唯一生产 `.go` 文件。
2. **与 Python/Rust 同构的 API 边界**：`internal/api/` 集中维护 `router.go`、`server.go` 及单数子包 `handler/`、`request/`、`response/`、`middleware/`。`request/` 按业务域拆文件与 `handler/` 对应，协议层不直连 `db`、`storage` 或算法包。
3. **合理化抽象与防上帝包**：无状态计算用包级函数，单替换点用函数类型，`internal/workflow` 在**消费者侧**定义最小接口解耦 `db`/`storage`/`engine` 并由 `bootstrap` 注入；仅在存在真实变体或生命周期边界时使用 Strategy/Factory，避免空壳接口。
4. **底层原生与纯领域隔离**：C/CGO/OpenCV 等原生桥接下沉到独立底层包（如 `internal/native/`），严禁放进业务域导致倒挂。同时检查**子包级与顶层领域级 DAG**。
5. **单元测试就近、集成验收分置**：L1 单元测试遵循 Go 惯例使用同包 `*_test.go`；L2/L3 集成、契约与架构门禁放在 `verification/tests/`（或 `tests/`）。
6. **门禁、驱动单点与宿主工具**：配置模板见 [golangci.yaml](assets/golangci.yaml)、[Makefile.in](assets/Makefile.in) 与 [dag_test.go](assets/dag_test.go)。数据库驱动仅限 `internal/db` 单点导入；`ffmpeg`/`ffprobe` 等宿主工具启动时显式探测能力，缺特性直接报错；构建临时目录放在仓外 `/tmp`。
