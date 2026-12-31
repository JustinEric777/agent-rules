# 业务边界与依赖检查

先用动词写普通入口、必须成立的规则、失败结果、数据所有者、写入与事务范围。在项目架构说明维护一行「能力｜术语和规则｜公开接口｜唯一写入路径｜允许依赖｜失败验证」。规则或生命周期独立时才分新上下文。入口增加复用原用例，介质变化只增适配器，跨域步骤由 workflow 编排。双向依赖先检查是否应合并，再考虑上移编排或提取稳定契约。

以下是根布局两项能力的最小配置示例。模块键采用最长完整前缀，嵌套名称用引号。domain 后为业务上下文名，跨入领域只导入 public 中的完整模块。只在 trusted 项目内核对真正公开的符号，不以文件名猜测责任。

```toml
[tool.engineering]
root = "."
package = ""
public = ["orders.public", "shipping.public"]

[tool.engineering.modules]
orders = "domain:orders"
shipping = "domain:shipping"
workflow = "workflow"

[tool.engineering.allowed]
orders = []
shipping = ["orders"]
workflow = ["orders", "shipping"]
```

订单负责登记与状态规则，发货只读公开订单快照，写入自己的发货记录。缺少订单时拒绝发货。跨域禁止操作对方私表、直接改状态或复用私有模型。以共享契约传递最小数据，事务由用例界定，连接由装配层提供。简单业务采用纯函数和显式参数。引入实体、聚合或 Protocol 前先指出身份、一致性或替换实现的实际需求。

角色上限由检查器固定，allowed 只能收窄。检查文件、职责模块和上下文的静态有向图。新增包和子域同时登记 modules 与 allowed，先盘点后 --check。include 可纳入默认跳过的目录，exclude 仅用于盘点，严格模式禁止隐藏 Python 源码。更改源码根、包前缀、角色与公开面必须评审扫描清单差异。禁止为通过检查变更归属或放宽规则。

静态检查不能证明动态导入、运行期回调与事件环、SQL 归属、框架注入、第三方包装或排除范围外的调用。检查报告中的写入和调用者是线索。评审数据写入点，以普通入口验证失败回滚、原件保留及其他进程回读。

报告里的 skipped 包括默认未扫描的目录和链接。盘点时对照版本库文件核对，特别是被默认跳过的 storage、output、logs，顶层有 Python 文件时必须审查并用 include 纳入。tests、plan、缓存、环境与第三方目录不应存放业务包。src 安装布局需设置 root="src/包名"、package="包名"，下属模块名省略包名前缀。角色为 api、sdk_entry、cli、entry（已有启动脚本）、bootstrap、workflow、domain:业务名、ai_pipeline、ai_model、db、store、task、config、logging、schemas、utils。采用按领域垂直分包的模块化单体时，可将 `领域.services` 登记为 `workflow` 角色以承接协议层调用，同时保持 `api` 不直连原始 `domain:*`。公开模块支持精确模块名或非私有包前缀（如 `"orders.public.*"`）。检查器对非 `db` 层的直接 SQL 写入与核心域/协议层的直接文件写入报硬错误，对 `cli`/`entry` 层的普通文件 I/O 记入人工复核线索；运行时拼接 SQL、经第三方封装的写操作及调用者真实身份仍需核实。

装配角色仍登记为 `bootstrap`，文件固定为源码根下的 `bootstrap.py`。CLI 包登记为 `cli`，核心模块为 `cli.cli`。CLI 与 HTTP 不互调，业务层不导入协议框架。管理型 CLI 可另设更严的标准库限制。详见[执行入口](entrypoints.md)。

## 静态依赖图和入口限制

文件、实际顶层包、按最长登记前缀合并的责任模块和 domain 业务上下文分别查环。不同责任模块在同一包内也可能形成包环。报告给出环上一点的最短返回路径和来源行。保留原包图，对合法的叶层契约按实际职责映射。allowed 只能收紧角色上限。

可选声明按源码根下的模块名填写，不带安装包前缀。键是存在的入口模块，值为禁止的本地模块或第三方包前缀。以下只示范写法，按实际项目登记。

```toml
[tool.engineering.entry_forbidden]
"cli.cli" = ["api.server", "torch"]
"api.query" = ["db", "sqlite3", "psycopg"]
```

检查直接、传递导入和父包初始化，按每个禁用前缀报告最短命中路径。限制表不是完整标准库允许表。管理命令若有标准库白名单仍执行原门禁。运行时插件、间接副作用、外部进程和真实写入归属须由隔离入口补证。

## 单点导入与多后端隔离（可选）

需要强约束关键驱动、动态导入或推理后端物理隔离时，可在 `[tool.engineering]` 追加声明式规则：

```toml
[tool.engineering.single_owner_imports]
"sqlite3" = ["db.connection"]
"importlib.import_module" = ["ai.model.factory"]

[tool.engineering.isolated_packages]
"ai.model.shared" = ["onnxruntime", "rknn", "rknnlite", "openvino"]
"ai.model.onnx" = ["ai.model.rk3588"]
"ai.model.rk3588" = ["ai.model.onnx"]
```

- `single_owner_imports` 限制指定导入或动态导入调用仅允许出现在登记的唯一模块中。
- `isolated_packages` 限制指定子包禁止导入所列本地或第三方前缀，保证共享预处理零推理运行时、多硬件后端互不交叉。
