# Rust 领域边界、合理化抽象与设计模式

先读[架构与三语言同构规范](architecture.md)确定 Crate 分层与单向 DAG，再按最小实现与 Rust 惯用方式组织代码。评审三问：谁保护这条规则？谁拥有状态、依赖及资源？删掉这层 Trait 或包装后，哪种实际能力会丢失？

## 1. DDD 领域边界与类型级不变式

- **让非法状态不可表示**：业务状态机优先用 Rust `enum`（携带各阶段专属数据），配合私有字段与校验构造函数保护领域不变式，避免入口、编排、SQL 各写一套状态校验。
- **Newtype 防错传**：业务标识（`ProjectId`、`TaskId`）、时长单位（`Milliseconds`）、规范化路径等使用 Newtype 结构体封装，在编译期阻断参数位置颠倒。
- **跨域不穿表、领域零 IO**：`app-domain-*` 不依赖 `tokio`、`axum`、`sqlx`、`rusqlite` 或外部网络客户端；跨域编排统一归 `app-workflow`，仅调用目标领域公开 API。

## 2. 从最小实现开始（Rust 惯用抽象与模式取舍）

| 场景 | 优先选择 | 避免 |
|---|---|---|
| 无状态计算或转换 | 模块自由函数 `fn`，显式借用切片/引用（`&[T]`、`&str`） | 建无状态空结构体或无意义方法链 |
| 具名快照、值对象 | 不可变 `struct`（按需 `#[derive(Debug, Clone, PartialEq)]`）或 `Arc<T>` 共享只读数据 | 到处 `Arc<Mutex<T>>` 共享可变状态 |
| 稳定身份与状态转换 | `enum` 状态机 + 领域聚合方法（消费所有权或返回新状态/明确 `Result`） | 用字符串字段 + 多处 `if/match` 分散判状态 |
| 静态已知的少量变体 | **`enum` 静态分发**（2–4 种编码器/策略/后端） | 为少量已知变体滥用 `Box<dyn Trait>` 或复杂泛型地狱 |
| 跨层依赖倒置边界 | 在 **`app-workflow/src/ports.rs`**（消费者侧）定义 1–3 方法的最小 `trait`，由 `bootstrap.rs` 注入 | 在 `app-db` 实现侧预建 Java 式 `IFoo`/`FooImpl` 或宽接口 |
| 多可选配置与构造 | 必填少于 4 项直接用 `Config` 结构体；确有复杂校验构造时再引入显式 Builder | 给简单 DTO 全套生成 Builder 或全局注册表 |
| 资源与租约释放 | RAII + `Drop` / 显式异步 `shutdown(self)` 配合 `CancellationToken` | 依赖隐式全局静态单例或静默忽略释放错误 |

## 3. 错误处理、`unsafe` 与异步并发红线

1. **错误分层（`thiserror` vs `anyhow`）**：
   - `app-domain-*`、`app-workflow`、`app-db`、`app-store`、`app-engine` 等库 crate 统一用 `thiserror` 声明强类型错误枚举，携带可映射的稳定错误语义；
   - `app-cli` 二进制入口允许用 `anyhow` 附加运维上下文，在最外层统一映射退出码与脱敏日志；
   - 生产代码开启 Clippy `unwrap_used`、`expect_used`、`panic` 拒绝，只在 `#[cfg(test)]` 允许。
2. **`unsafe` 单点收口**：
   - 根 `Cargo.toml` 设置 `[workspace.lints.rust] unsafe_code = "forbid"`；
   - 仅 `crates/app-native` 覆盖为 `unsafe_code = "deny"` 与 `unsafe_op_in_unsafe_fn = "deny"`，每处 `unsafe` 块必须附 `// SAFETY:` 注释说明前置不变式，对外全部暴露安全 Rust API。
3. **异步与 CPU 隔离**：
   - 媒体解码、视觉算法、音频混音等 CPU 密集任务严禁阻塞 `tokio` worker 线程，统一交由 `tokio::task::spawn_blocking` 或独立 `rayon` 线程池执行，并配有界信号量控制并发峰值；
   - 严禁跨 `.await` 持有 `std::sync::MutexGuard`（由 `clippy::await_holding_lock` 强制拦截）。

## 4. 代码风格与导入顺序

- 使用 [rustfmt.toml](../assets/rustfmt.toml) 统一 100 列与 `StdExternalCrate` 三段导入分组（标准库 / 外部 Crate / 本仓模块），与 Python Ruff `I`、Go `goimports` 保持一致。
- 命名遵循 Rust API Guidelines：类型与 Trait 用 `UpperCamelCase`，函数/模块/变量用 `snake_case`，常量用 `SCREAMING_SNAKE_CASE`，转换方法区分 `as_`（零成本借用）、`to_`（分配拷贝）、`into_`（消费所有权）。
