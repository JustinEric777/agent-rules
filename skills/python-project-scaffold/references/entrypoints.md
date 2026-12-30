# Python 执行入口

用[分层表](architecture.md)确定依赖方向。先从调用者、操作、数据所有者、权限和失败后的回读开始，选最少的入口。项目 README 记录实际命令和启动责任，接口文档列明状态与响应。以下路径按 root 展示，src 安装后加实际包名前缀，如 `python -m sample.cli.command`、`sample.api.app:app`。

## 选择调用路径

| 意图 | 路径与职责 |
|---|---|
| 本机业务命令 | cli/command.py → workflow 用例，或从 bootstrap 取得装配好的用例。协议层解析文本，返回退出码 |
| HTTP | ASGI 宿主 → api/app.py → router → handler → 同一用例。轻量 WSGI 可从 api.router:application 直接分派 |
| 远程客户端 | CLI 经正式 HTTP 契约发送请求，显式配置地址、身份、超时和重试，失败不得回退到本机写库 |
| 前台服务 | 选择 server 时用 `python -m api.server --host 127.0.0.1 --port 8000`。仅处理启动配置，交给 ASGI 服务器 |
| 管理命令 | 仅项目真的拥有启停时提供 start、stop、restart、status。例 `python -m cli.command status` 只用标准库查询进程身份和就绪端点，按需委托 cli/service.py。不得导入业务应用、模型和数据库 |

协议适配器互不调用，也不通过子进程绕行。规则、权限策略、业务默认值、事务边界、幂等和失败回滚在同一 workflow 与领域内维护。入口提取可信身份，授权交给用例。bootstrap 注入具体仓储与文件适配器，领域和 workflow 不导入框架、进程或装配层。业务错误带稳定类型，适配器保留原因链，只返回可公开的信息。

## 命令协议

- 默认 argparse，`main(argv: list[str] | None = None) -> int`。在模块保护下 `raise SystemExit(main())`。导入、帮助和解析失败不构造业务资源。只保留 cli/command.py 作为命令入口，不增加 __main__.py、main.py、run.py 或旧别名。
- 命令与长参数小写短横线，内部 snake_case。主解析器和子解析器均禁用缩写。多命令再拆 build_parser、register、dispatch，使用 required 子命令和显式处理函数。独立能力多时拆 commands/，复用输出或错误映射时才建 output.py、errors.py。
- 正常数据到 stdout。日志、进度、警告和备份提示到 stderr，脱敏，不回显私有路径、凭据或堆栈。只在有消费方时增加 --json、--quiet。承诺 JSON 时整个 stdout 是一个可解析值，文档说明失败返回结构或空流。操作计划和写入成功分开判断。
- 成功 0，运行故障 1，用法或输入错误 2，显式处理用户中断时 130。argparse 可直接以 SystemExit 完成帮助或报错。只捕获明确类型，运行故障在最外层记录安全诊断，避免将任意 ValueError 当作用户错误。已有 Click、Typer 及项目退出码保留契约。

## HTTP、配置和进程

- api/app.py 的 create_app() 每次创建独立应用、注册一次路由，对外暴露 app。api/router.py 只登记方法、路径和 handler。handler 映射用例与响应，request/、response/ 表达协议模型。跨请求传输规则才建 middleware/，注入已有用例或请求上下文才建 dependencies.py。无资源时无需空容器。
- api/server.py 解析 host 和 1–65535 端口，默认回环。配置明确参数、部署环境、项目默认值的优先级，在启动路径校验。模块导入不能监听、写业务数据或加载模型。进程资源由应用 lifespan 通过 bootstrap 获取和关闭，请求与命令资源由上下文管理器持有，部分初始化失败也要释放。用例失败回滚后从原仓储回读。
- 协议格式按项目返回 400 或 422。按公开契约映射业务拒绝、未授权、资源缺失 404、冲突 409。未预期故障返回安全 5xx，日志保留可关联诊断。避免将内部错误暴露为请求错误。
- systemd、容器或平台托管的项目沿用原宿主。管理方记录启动参数来源和实例身份，核对 PID、启动时间与可执行文件，等待有界就绪探测。停止前再次确认归属，先优雅停止并回读进程、端口和资源。失败或超时先报告实际状态，由管理方按原部署流程恢复旧配置与版本。不得凭端口强杀或并行托管。

## 标签链与验收

默认 cli,workflow。workflow 必选，至少选 cli、api（WSGI）、fastapi 中一项。两个 HTTP 实现互斥。只给 fastapi 追加 server。数据库任选 sqlite 或 postgresql，独立样例不参与标签链。

| 输入 | 共享执行 | CLI | WSGI GET /label | FastAPI POST /label |
|---|---|---|---|---|
| `" demo "` | workflow.labels.normalize 一次 | stdout 一行 demo，0 | 查询参数 label，200 文本 demo | JSON 字段 label，200 `{"label":"demo"}` |
| 全空白 | 同一 InvalidLabel | stderr 含 empty label，2 | 400 文本 empty label | 400，detail 为 empty label |
| 缺参数或空串 | 先按协议验证 | 2 | 400 | 422 |

空仓预览后生成。存量先只读盘点命令、脚本、应用导入串、部署调用方、权限、输出和原数据，特别保留既有 api.router:app。逐条业务链保存成功与失败基准，提取共同用例，原入口逐个接回。偏差时仅恢复本步。不得用空仓模板覆盖定制。

最少实测导入和帮助、成功及失败双流、请求与错误、同用例调用次数或写入回读、默认架构门禁。启用前台启动才补隔离端口、就绪、请求、停止和释放。静态依赖通过无法证明动态调用、鉴权、重复写入、资源回收和实际部署一致。

分别核对管理 CLI 的轻量导入、进程 SDK 的双流与退出、查询路径的依赖闭包。帮助和导入用独立进程验证。查询不得隐式装配写入端或训练依赖。冻结程序从新位置启动，并核对宿主版本、实际设备和资源解析。
