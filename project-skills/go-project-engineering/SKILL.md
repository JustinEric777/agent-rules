---
name: go-project-engineering
description: "用于 Go 后端工程的 DDD 领域边界、目录分层、单文件入口收敛、双级单向 DAG 门禁、合理化抽象与设计模式取舍、原生 CGO 隔离及宿主工具探测。普通文案或纯前端修改无需触发。"
license: MIT
---

# Go 工程架构与质量门禁

先读目标仓库的 `AGENTS.md`、`go.mod`、`Makefile`、架构说明和现有测试，再按[架构与门禁规范](references/architecture.md)和[领域与代码设计](references/code-design.md)实施。

1. **DDD 领域归属与四单文件入口收敛**：同一业务规则与写入路径归唯一领域拥有，跨域由 `workflow` 编排且禁止穿表。`cmd/<app>/main.go` 仅转交 `internal/cli/command.go`；`internal/bootstrap/bootstrap.go` 独占依赖装配；`internal/app/app.go` 独占服务生命周期（API、Worker、Socket 与优雅关闭）。每目录保持唯一生产 `.go` 文件，防止入口与装配散落。
2. **与 Python 同构的 API 边界**：`internal/api/` 集中维护 `router.go`、`server.go` 及单数子包 `handler/`、`request/`、`response/`、`middleware/`。`request/` 按业务域拆文件与 `handler/` 对应，避免单个巨型 `requests.go`。协议层不直连 `db`、`storage` 或渲染算法。
3. **合理化抽象、模式取舍与防上帝包**：从最小实现演进——无状态计算用包级函数，单替换点用函数类型，`internal/workflow` 在**消费者侧**定义最小接口解耦 `db/repository`、`storage`、`engine` 并由 `bootstrap` 注入；仅在存在真实变体或生命周期边界时使用 Strategy、Factory 或组合对象，避免 Java 式空壳接口与空转发。文件数或代码量持续增长时按业务能力拆分子服务或子包，避免把全部用例挂在单一巨型结构体上。
4. **底层原生与纯领域隔离**：共享 C/CGO/OpenCV/LibRaw 等原生桥接下沉到独立底层包（如 `internal/native/`），严禁放进业务域导致 `media → domain` 概念倒挂。核心算法包不直接依赖网络推理客户端或数据库。同时检查**子包级与顶层领域级 DAG**。
5. **单元测试就近、集成验收分置**：L1 单元测试遵循 Go 惯例使用同包 `*_test.go`，无需引入脆弱的“白盒 overlay”；L2/L3 集成、接口契约与架构门禁放在 `verification/tests/`（或 `tests/`）。
6. **门禁与宿主工具**：提交前核对 `gofmt`、`goimports`（标准库/第三方/本模块三段分组）、`go vet` 与 `golangci-lint`（至少开 `errcheck`、`staticcheck`、`bodyclose`、`ineffassign`）。外部驱动（如 `go-sqlite3`）限制在 `internal/db` 单点导入；`ffmpeg`/`ffprobe` 等宿主工具启动时显式探测能力，缺特性直接报错，禁止静默降级或随包塞二进制；构建临时目录放在仓外 `/tmp`。

可直接参考并按目标模块路径裁剪 [Go DAG 门禁模板](assets/dag_test.go)。接入通用 Plan/Session 工作区时使用 `init_workspace.py --profile general`，不引入 Python 专属检查器。
