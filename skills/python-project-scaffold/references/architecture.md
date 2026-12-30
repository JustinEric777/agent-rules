# Python 工程基线

只创建首条业务链需要的模块。公共函数标注输入与结果，路径和时间单位可辨认，边界映射异常，装配层管理资源释放。根据[入口规范](entrypoints.md)从命令或 HTTP 处理器调用 workflow.labels。替换示例时同步公开入口、调用者、文档及正反测试。

| 模块 | 责任 | 可依赖 |
|---|---|---|
| cli/command.py | main(argv)、参数、退出码，按需拆 service.py | workflow、装配入口 |
| api/app.py、api/server.py | 应用工厂与生命周期、可选前台进程 | router、装配入口或 ASGI 宿主 |
| api/router.py | 注册路由，轻量 WSGI 可直接分派 | handler、协议模型 |
| api/dependencies.py | 按需适配已装配依赖 | bootstrap、用例契约 |
| api/handler | 协议转换、错误映射 | request、response、middleware、workflow，接收已装配的依赖 |
| api/request、response、middleware | 协议模型与传输规则 | 不反向调用 handler |
| workflow | 用例顺序、业务事务范围 | 领域、存储接口 |
| 领域 | 业务规则 | 不依赖入口和装配 |
| db、store | 参数化 SQL、文件发布，分别拥有写入边界 | 领域数据与驱动 |
| bootstrap | 具体实现注入、配置和连接生命周期 | 用例与适配器 |

按实际包在 pyproject.toml 的 tool.engineering.allowed 登记允许的模块依赖，modules 标注角色，public 列出公开领域模块。禁止文件和包循环，动态导入、跨进程及外部调用另行审查。Python 采用 UTF-8、LF、四空格、双引号、88 列，按目标最低版本配置 Ruff。用普通入口验成功和典型失败，有持久化时核对回读及回滚。

最小工具从 cli → workflow 开始，HTTP 服务加协议层，多领域项目按独立规则拆分。只有 bootstrap 选择具体 db/store。管理 CLI 可选择仅依赖标准库。config 解析设置，task 声明任务契约，schemas 传递稳定数据，utils 保持纯函数。一个领域拥有一套规则和写入路径。见[领域边界](module-boundaries.md)、[代码设计](code-design.md)及[编码约定](coding-style.md)。

新增业务沿入口、用例、领域公开契约和适配器追踪。领域内维护不变量，bootstrap 注入具体仓储或模型适配器，任务层传递取消和租约，配置只解析和校验。先复用现有写入者，再决定是否需要独立模块。外部资源按创建、接纳和释放核对失败路径。
