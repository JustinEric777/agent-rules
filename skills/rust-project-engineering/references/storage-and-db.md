# Rust 数据库驱动与存储适配

通用数据库选型、存储边界、Schema 主源契约、可替换数据集、DB 队列、人工与派生隔离以及回读回滚基线，统一以同级 [跨语言数据库与存储设计基线](../../engineering-workspace/references/database-design.md) 为唯一来源。本文件只保留 Rust 专属驱动与惯用法。

## 1. 单点驱动所有权与异步隔离

- `rusqlite`、`sqlx`、`diesel`、`deadpool-postgres` **只允许在 `*-db` Crate 的 `Cargo.toml` 声明**，并在根 `Cargo.toml` 的 `[workspace.metadata.engineering.single_owner_deps]` 登记，由 `check_workspace_dag.py` 强制阻断。
- 连接池在 `*-cli` 的 `bootstrap.rs` 显式构造并注入，禁止全局 `OnceLock<Pool>` 隐式持有连接；在 `tokio` 异步运行时调用同步驱动（如 `rusqlite`）必须移交 `tokio::task::spawn_blocking`。

## 2. 事务、错误映射与迁移

- `*-workflow` 通过消费者侧窄 `trait` 界定事务边界，`*-db` 使用参数绑定（`?1`/`$1`）或 `sqlx` 编译期检查查询，返回 `Result<T, DbError>`（`thiserror`），严禁生产路径 `.unwrap()`/`.expect()`。
- 推荐以有序 SQL 文件配合 `sqlx migrate` 或显式版本表管理迁移；测试使用临时目录或独立隔离库验证回滚与新连接回读。
