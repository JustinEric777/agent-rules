# Python 工程实现与验收

以 [职责表](architecture.md) 和首条普通业务链选择能力。默认 `cli,workflow`。WSGI 使用 `api`，FastAPI 使用 `fastapi`，二者互斥。SQLite 和 PostgreSQL 只选其一，样例直接来自本 Skill 的 `assets/db/` 并遵循[Python 数据库适配](db-python.md)。新增真实适配器时同步依赖表和测试。

| 关注点 | 推荐方式 | 应拦截的情况 |
|---|---|---|
| CLI | `main(argv)` 负责解析、映射错误与退出码，管理服务按需拆 `service.py` | 模块导入即启动服务 |
| HTTP | 统一路由，`request` 校验、`handler` 调用用例、`response` 映射输出，传输行为按需归 `middleware` | 协议模型导入 `handler`，入口自行提交事务 |
| 数据 | `bootstrap.py` 注入显式配置，用例界定事务，仓储参数化写入。失败回滚后用新连接回读 | 模块级连接、动态拼接值、写失败覆盖原件 |
| 配置与资源 | 显式参数优先，环境和项目默认值按文档解析，`Path` 定位资源，UTC 和时间单位可辨。日志携带请求标识并脱敏 | 隐式依赖开发机路径、日志打印凭据、异常路径泄漏句柄 |
| 验证 | 先记录契约，再验证成功、失败与保留行为。沿用项目工具，局部修复仅检查相关文件 | 用脚本枚举、空收集、旧收据替代实跑 |

依赖检查支持 `tool.engineering.root`、`package`、`include` 和 `exclude`。后两项用相对源码根的路径前缀数组。`include` 可显式纳入默认排除的源码，`exclude` 优先，严格检查禁止排除源码。隐藏目录、环境、缓存、链接及归档不遍历。动态加载与跨进程调用需另审。根布局与安装布局共用声明格式。

新仓与存量共用[领域边界](module-boundaries.md)、[代码设计](code-design.md)及[代码风格](coding-style.md)。示例资产由 `tests/order_sample.py` 按登记、履约、取消三步装入临时仓，验证后自动回收。纯 HTTP 可省略 `cli`，前台启动仅在 `fastapi` 组合添加 `server`，详见[执行入口](entrypoints.md)。

跨语言通用基线按改动查阅同级 `engineering-workspace` 的[通用代码设计](../../engineering-workspace/references/code-design.md)、[通用数据库设计](../../engineering-workspace/references/database-design.md)、[资源与失败](../../engineering-workspace/references/resource-lifecycle.md)、[公开契约与历史](../../engineering-workspace/references/contracts-and-migrations.md)、[验证与留存](../../engineering-workspace/references/verification.md)、[可观测性](../../engineering-workspace/references/observability.md)、[安全基线](../../engineering-workspace/references/security-baseline.md)与[本地工作区](../../engineering-workspace/references/workspace.md)。
