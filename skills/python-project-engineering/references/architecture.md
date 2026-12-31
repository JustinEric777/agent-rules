# Python 工程基线

只创建首条业务链需要的模块。公共函数标注输入与结果，路径和时间单位可辨认，边界映射异常，装配层管理资源释放。根据[入口规范](entrypoints.md)从命令或 HTTP 处理器调用 workflow.labels。替换示例时同步公开入口、调用者、文档及正反测试。

| 模块 | 责任 | 可依赖 |
|---|---|---|
| cli/cli.py | 唯一命令入口 main(argv)，参数、分发、输出与退出码 | workflow、装配入口、config |
| api/app.py、api/server.py | 应用工厂与生命周期、可选前台进程 | router、装配入口、config 或 ASGI 宿主 |
| api/router.py | 注册路由，轻量 WSGI 可直接分派 | handler、协议模型 |
| api/dependencies.py | 按需适配已装配依赖 | bootstrap、用例契约 |
| api/handler | 协议转换、错误映射 | request、response、middleware、workflow，接收已装配的依赖 |
| api/request、response、middleware | 协议模型与传输规则 | 不反向调用 handler |
| sdk_entry（可选独立推理/SDK 服务） | 独立轻量服务入口，不引入工作台装配；服务端与客户端拆分，不合并为单文件巨石 | workflow、config、ai_pipeline |
| workflow（services/、stages/、ports.py） | 用例顺序、后台阶段流水、Protocol 端口与业务事务范围 | 领域、task、config、ai_pipeline、存储接口 |
| ai_pipeline | 全仓唯一对外模型推理出口，管理租约与计时收据 | ai_model、config |
| ai_model | 模型基类、工厂、加载器、纯数值 shared 与物理隔离的硬件后端 | config（严禁反向依赖业务或跨后端互导） |
| 领域 | 纯业务规则与算法（导入闭包零 Web/DB/AI 运行时） | 同级公开领域契约、task 契约；不依赖入口和装配 |
| db、store | 参数化 SQL（驱动单点收口于 db/connection）、文件发布，分别拥有写入边界 | 领域数据、config 与驱动 |
| bootstrap.py | 单文件装配具体依赖，管理连接与资源释放 | 用例、配置、ai_pipeline 与适配器 |
| logging、config、task、schemas、utils | 结构化日志、配置解析、任务租约原语、稳定 DTO 与纯工具 | config 仅依赖 schemas/utils；logging 仅依赖 config/schemas/utils |

按实际模块或包在 pyproject.toml 的 tool.engineering.allowed 登记允许的模块依赖，modules 标注角色，public 列出公开领域模块。禁止文件和包循环，动态导入、跨进程及外部调用另行审查。Python 采用 UTF-8、LF、四空格、双引号、88 列，按目标最低版本配置 Ruff。用普通入口验成功和典型失败，有持久化时核对回读及回滚。

需要装配时，整个项目只用一个 `bootstrap.py`。根布局放在源码根，src 布局放在 `src/<包名>/bootstrap.py`。不建 `bootstrap/` 包，不按业务、协议或资源拆装配文件。可在文件内使用具名构造函数和上下文管理器。`bootstrap.py` 只做接线与资源生命周期管理，**禁止混入后台 Worker 主循环、CLI `main` 入口或 stdout/stderr 文件描述符重定向**。若装配膨胀，把业务分支与事务决策归还 workflow，把后台循环归入 cli/worker 入口，把连接、驱动和资源实现归还适配器。导入时不打开资源，没有实际装配需求时省略此文件。

中大型 Python 工程优先在 `workflow/` 下采用 `ports.py`（Protocol 端口）+ `services/`（同步用例）+ `stages/`（后台阶段流水）组织编排，保持核心业务与视觉/数值算法包不直接依赖 Web、数据库或模型推理运行时。

最小工具从 cli → workflow 开始，HTTP 服务加协议层，多领域项目按独立规则拆分。只有 bootstrap 选择具体 db/store。管理 CLI 可选择仅依赖标准库。config 解析设置，task 声明任务契约，schemas 传递稳定数据，utils 保持纯函数。一个领域拥有一套规则和写入路径。见[领域边界](module-boundaries.md)、[代码设计](code-design.md)及[编码约定](coding-style.md)。

新增业务沿入口、用例、领域公开契约和适配器追踪。领域内维护不变量，bootstrap 注入具体仓储或模型适配器，任务层传递取消和租约，配置只解析和校验。先复用现有写入者，再决定是否需要独立模块。外部资源按创建、接纳和释放核对失败路径。
