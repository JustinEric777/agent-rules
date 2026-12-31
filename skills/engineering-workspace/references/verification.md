# 定向验证与证据复用

先写一行级别、风险、已有证据、待补与排除。L0 只读源码、配置和链接。L1 选受影响的单元测试、类型或静态检查。L2 用隔离工程验证入口、跨模块写入、持久化、恢复和失败。L3 只做明确授权专项，先固定平台、样本、指标、轮次和停止条件。以能证明目标的最小集合为准。

产品回归用 tests/，按需用根 verification/ 做产品专项。协作工具用 plan/tests/，协作收据归 plan/verification/。沿用现有执行器与字段，缺少时记录实际命令与断言，不为普通工程强制增加执行器。同范围同场景互斥，reports/current/<场景>/result.json 仅留一个当前结果，失败替换旧成功。中断或 running 先核对锁、进程和归属，不推断已完成。

以下是逻辑字段示例。保留原 status、scene 或 scenario、returncode、计数及原始证据指针，缺项标明未知。`candidate` 可为摘要字符串，或包含 `source_digest`/`digest`/`sha256`/`commit`/`id` 的结构化对象。已有收据只读。任务进度由检查点维护。

```json
{"scope":"workspace","level":"L2","scenario":"upgrade","candidate":"example-digest","inputs":["verified legacy manifest"],"environment":"Python 3.12, Linux","command":"python -I -B plan/tools/workspace.py check","assertions":["manifest and navigation"],"status":"passed","returncode":0,"count":1,"evidence":"inline result","limits":"isolated workspace"}
```

| 归一结果 | 解释 |
|---|---|
| passed / failed | 执行了目标断言且通过，或发生错误。零收集、仅退出零不能证明通过 |
| reused | 引用可回读的原始通过收据及本次比较依据，不冒充新实测 |
| enumerated / skipped | 仅枚举、明确跳过，均未执行目标断言 |
| blocked / not_run | 缺少权限或前置条件、尚未执行。说明解除条件 |

只复用同一受影响源码、依赖、配置、输入、工具、设备和断言，复用链必须追到原始实测。模型、数据库、部署或冻结位置变化使相应证据失效。AST 等价仍检查行号、资源和分发。纯文档变更只查相关链接与示例。普通产品测试已执行门禁时不再重复执行。

对于算法核心、分数时间轴、配置/协议解析器与工程编解码器，在确定性单元夹具之外优先补充**属性/模糊测试**（Python `hypothesis`、Go `go test -fuzz`、Rust `proptest`）以覆盖边界与异常输入，并用**确定性黄金快照（Golden Tests）**锁定关键数值或序列化输出。

先核实挂载点、余量、副本、构建、并发缓存及临时写入峰值。空间不足分批、复用只读输入或更换授权区域。隔离 HOME、TMPDIR、缓存和可写数据。等待子进程退出，核对归属、引用、挂载、链接和回退用途后，仅回收本轮私有临时区。不要追随链接、跨挂载或按时间批删。保留最小收据和独立回退来源。

## 跨机验证与资源预算清单

- **隔离完整性**：只切换 `cwd`/`HOME` 无法隔离锚定源码根的配置；启动前核实加载来源与所有写入路径均指向仓外私有临时根（如 `/tmp` 下的独立 `0700` 目录），禁止在同级工作空间堆积临时副本或硬链接生产/模型文件。
- **跨机传输与授权**：远端 SSH 复用固定 `known_hosts`，传输前只读核算目标卷可用空间、累计占用与新增峰值，并预留安全余量；按授权限定远端磁盘与执行时长预算，超额立即停在对应分支，不沿用旧会话或历史版本的板端授权。

## 最小通用 CI 示例（复用统一 `Makefile` 契约）

各语言项目按统一 `Makefile` 暴露 `fmt`/`lint`/`test`/`arch`/`verify` 后，CI 只需调用唯一入口即可，避免在多处维护漂移命令：

```yaml
name: verify
on: [push, pull_request]
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      # 按语言安装锁定工具链（Python: uv sync --frozen / Go: setup-go / Rust: rust-toolchain.toml）
      - run: make verify
```
