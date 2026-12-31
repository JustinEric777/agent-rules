# 跨语言分层与同构总览

不同语言项目共享同一套 **DDD 领域边界 + 单向 DAG + 显式装配 + 唯一写入所有权** 架构原则，具体落地语法由各语言 Skill 的门禁守护。

## 一、核心不变量（四栈共用）

1. **单向依赖有向无环图（DAG）**：入口层（CLI/HTTP）仅依赖用例编排与装配层；编排层（workflow）依赖领域与抽象端口，不反向依赖入口或具体存储/协议框架；领域层（domain）保持零 Web、零数据库驱动、零推理运行时污染。
2. **唯一装配与生命周期归属**：具体依赖（数据库连接池、文件存储、外部客户端、模型运行时）只在单一装配入口创建并负责有序释放，禁止模块导入时隐式打开资源。
3. **唯一写入所有权**：每个持久化表或外部写入目录只有一个明确所有者；跨域协作在用例层完成，禁止穿透其他领域的私有表。
4. **合理化抽象**：优先纯函数、值对象与窄接口；只有出现真实多实现或边界隔离收益时才引入抽象或设计模式，避免空转发层。

## 二、Python / Go / Rust / 前端分层同构对照

| **逻辑层** | **Python（`python-project-engineering`）** | **Go（`go-project-engineering`）** | **Rust（`rust-project-engineering`）** | **前端（`frontend-engineering`）** |
|---|---|---|---|---|
| **协议/展示入口** | `cli/cli.py`、`api/{app,router,handler,request,response,middleware}` | `cmd/<app>/main.go`、`internal/cli`、`internal/api/{router,handler,request,response,middleware}` | `<prefix>-cli`、`<prefix>-api` | `pages/`、`components/`、`hooks/` |
| **装配入口** | 根或包根唯一 `bootstrap.py` | `internal/bootstrap/bootstrap.go` | `<prefix>-cli` 启动装配函数 | `app/providers` |
| **用例编排** | `workflow/{services,stages,ports.py}` | `internal/workflow`（消费者侧接口） | `<prefix>-workflow`（trait 端口） | `services/`、`stores/` |
| **纯领域核心** | `domain:<name>`（`public` 显式导出） | `internal/domain` | `<prefix>-domain-core` | `types/`、`utils/` |
| **持久化与外部适配** | `db/`、`store/`、`ai_model/` | `internal/db`、`internal/storage`、`internal/native` | `<prefix>-db`、`<prefix>-native`（唯一允许 `unsafe`） | API 客户端与本地缓存适配 |
| **静态架构门禁** | `inspect_project.py --check` | `verification/tests/architecture/dag_test.go`（`go test`） | `check_workspace_dag.py` + `cargo` 编译器 | `check_dependencies.mjs` |

## 三、配套通用基线

- [通用领域与代码设计](code-design.md)
- [通用数据库与存储设计](database-design.md)
- [资源生命周期与并发背压](resource-lifecycle.md)
- [公开契约、统一错误与历史迁移](contracts-and-migrations.md)
- [可观测性（结构化日志、探针与指标）](observability.md)
- [安全与供应链基线](security-baseline.md)
- [定向验证分级与属性/快照测试](verification.md)
- [本地工作区与版本迁移](workspace.md)
