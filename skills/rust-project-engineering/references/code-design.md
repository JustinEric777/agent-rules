# Rust 惯用抽象与代码设计

通用 DDD 领域归属、评审三问与合理化抽象决策树以同级 [跨语言领域边界与代码设计基线](../../engineering-workspace/references/code-design.md) 为唯一来源。先读[架构与三语言同构规范](architecture.md)确认 Crate 分层与单向 DAG，本文件只保留 Rust 专属惯用法。

## 1. Rust 惯用抽象与模式取舍

| 场景 | Rust 优先选择 | 避免 |
|---|---|---|
| 无状态计算或转换 | 模块自由函数 `fn`，显式借用切片/引用（`&[T]`、`&str`） | 建无状态空结构体或无意义方法链 |
| 具名快照、值对象 | 不可变 `struct` + Newtype（如 `OrderId`、`Milliseconds`）编译期防错传；只读共享用 `Arc<T>` | 到处 `Arc<Mutex<T>>` 共享可变状态 |
| 稳定身份与状态转换 | `enum` 状态机（让非法状态不可表示）+ 领域聚合方法返回明确 `Result` | 用字符串字段 + 多处 `if/match` 分散判状态 |
| 静态已知的少量变体 | **`enum` 静态分发**（2–4 种策略/后端） | 为少量已知变体滥用 `Box<dyn Trait>` 或复杂泛型地狱 |
| 跨层依赖倒置边界 | 在 **`*-workflow/src/ports.rs`**（消费者侧）定义 1–3 方法最小 `trait`，由 `bootstrap.rs` 注入 | 在 `*-db` 实现侧预建宽大接口或 Java 式 `IFoo`/`FooImpl` |
| 多可选配置与构造 | 必填少于 4 项直接用 `Config` 结构体；确有复杂校验才建显式 Builder | 给简单 DTO 全套生成 Builder 或全局注册表 |
| 资源与租约释放 | RAII + `Drop` / 显式异步 `shutdown(self)` 配合 `CancellationToken` | 隐式全局静态单例或静默忽略释放错误 |

## 2. 错误分层、`unsafe` 与异步并发红线

1. **错误分层**：库 Crate 统一用 `thiserror` 强类型错误枚举，二进制入口可用 `anyhow` 串联运维上下文；生产代码拒绝 `unwrap_used`、`expect_used`、`panic`（仅 `#[cfg(test)]` 允许）。
2. **`unsafe` 单点收口**：根 `Cargo.toml` 设 `[workspace.lints.rust] unsafe_code = "forbid"`，仅 `*-native` 覆盖为 `deny` + `unsafe_op_in_unsafe_fn = "deny"` 且每处 `unsafe` 附 `// SAFETY:` 契约。
3. **异步与 CPU 隔离**：CPU 密集任务交 `tokio::task::spawn_blocking` 或独立 `rayon` 线程池并配有界信号量；严禁跨 `.await` 持有 `std::sync::MutexGuard`（`clippy::await_holding_lock` 阻断）。

## 3. 代码风格与导入顺序

- 使用 [rustfmt.toml](../assets/rustfmt.toml) 统一 100 列与 `StdExternalCrate` 三段导入分组；遵循 Rust API Guidelines（`as_`/`to_`/`into_` 转换命名）。
