# Go 工程架构与门禁规范

本规范面向中大型 Go 服务端与本地/边缘工作台后端，保持与 Python 工程一致的 **DDD 领域边界 + 单向 DAG** 分层心智模型，同时遵循 Go 社区惯例。具体抽象与设计模式取舍见[领域与代码设计](code-design.md)。

## 1. 标准目录与单向分层

```text
<project-root>/
├── cmd/<app>/main.go              # 唯一入口，仅转交 internal/cli
├── internal/
│   ├── cli/command.go             # 唯一命令分发与退出码
│   ├── bootstrap/bootstrap.go     # 唯一组合根，装配依赖并注入端口实现
│   ├── app/app.go                 # 唯一生命周期管理（HTTP/Worker/Socket/优雅关闭）
│   ├── api/
│   │   ├── router.go              # 路由总装
│   │   ├── server.go              # 服务与中间件装配
│   │   ├── handler/               # 按业务拆分的 HTTP 处理器（零 SQL/零业务算法）
│   │   ├── request/               # 与 handler 同维度拆分的请求解析与校验
│   │   ├── response/              # 统一信封、错误码与流式响应
│   │   └── middleware/            # 鉴权、访问日志、压缩、来源校验
│   ├── worker/                    # 后台任务领取、租约续期与取消响应
│   ├── workflow/                  # 用例编排（消费者侧小接口；大项目按域拆子包/子服务）
│   ├── <domain>/                  # 纯业务领域模型与数值算法（零 DB/HTTP/网络引擎依赖）
│   ├── media/                     # 媒体解码、音视频处理（禁止反向依赖上层业务域）
│   ├── native/                    # 共享 C/CGO/原生库桥接（位于底层，供 media 与算法共用）
│   ├── db/                        # 连接、迁移（migrations/）、模型（model/）、仓储（repository/）
│   ├── storage/                   # 受限目录访问、无软链打开、暂存与原子发布
│   ├── engine/                    # 外部推理/SDK 协议客户端（隔离网络与并发槽）
│   ├── config/                    # 严格配置解析（KnownFields）
│   ├── logging/                   # 结构化 slog JSON 日志与轮转
│   └── i18n/                      # 本地化与错误提示映射（仅协议层使用）
├── verification/tests/            # L2/L3 集成、架构 DAG、路由文档一致性与 E2E 测试
└── docs/                          # architecture.md、workflow.md、api.md、deployment.md
```

## 2. 关键防退化红线

| 常见退化 | 纠偏规范 |
|---|---|
| `internal/workflow` 膨胀成数十文件上帝包并直连 `db`/`storage`/`engine` | 在 `workflow` 消费者侧声明最小端口接口，由 `bootstrap.go` 注入实现；超过 ~15 文件或 ~3,000 行时按业务能力拆分为独立子服务或子包 |
| 通用 C/OpenCV 桥接放在某个业务域导致 `media → domain` 倒挂 | 将共享原生算子下沉到 `internal/native/`（或纯像素基础包），同时在 `dag_test.go` 开启顶层领域包级 DAG 检查 |
| 禁止包内 `*_test.go` 迫使维护“白盒 overlay” | L1 单元测试采用标准同包 `*_test.go`（Go 编译天然排除测试文件）；L2/L3 跨模块与架构验收放 `verification/tests/` |
| 全部请求结构体堆在单个 `requests.go` | `internal/api/request/` 与 `internal/api/handler/` 按同业务维度拆文件 |
| 仅跑 `gofmt` + `go vet`，缺失错误与资源泄漏静态检查 | 补齐 `goimports` 三段分组、`golangci-lint`（`errcheck`、`staticcheck`、`bodyclose`、`ineffassign`）与可选漏洞审计 `govulncheck ./...`，保持与 `gopls` 语义一致；在 `dag_test.go` 锁定驱动单点导入（如 `go-sqlite3` 仅限 `internal/db`） |
| 构建脚本在仓库根创建临时目录或静默降级宿主工具 | 临时构建与原生编译输出统一放仓外 `/tmp` 私有目录；宿主 `ffmpeg`/`ffprobe` 启动时探测所需解码器/滤镜，缺失则显式报错 |

## 3. 架构与文档门禁

- 使用 [dag_test.go](../assets/dag_test.go) 校验：
  1. `TestAssembly`：四单文件入口约束；
  2. `TestImports`：全量生产包白名单、子包级 DAG、顶层领域级 DAG、以及关键外部依赖单点导入约束；
  3. `TestLayerTolerance`：显式反向边界拒绝矩阵。
- 推荐配套 `docs_test.go`：校验核心文档锚点、链接及路由清单与 `internal/api/router.go` 实际注册路径一致。
