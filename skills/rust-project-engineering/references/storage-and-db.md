# Rust 存储与数据库工程规范

本规范取代为 Rust 单独拆设数据库 Skill 的重型模式，聚焦驱动单点所有权、连接池、事务边界、迁移与零 panic 约束。

## 1. 单点驱动所有权与连接池

- 数据库驱动（如 `rusqlite`、`sqlx`、`diesel`、`deadpool-postgres`）**只允许在 `*-db` Crate 的 `Cargo.toml` 声明**，并在根 `Cargo.toml` 的 `[workspace.metadata.engineering.single_owner_deps]` 登记，由 `check_workspace_dag.py` 强制阻断业务层与入口层直连。
- 连接池在 `*-cli` 的 `bootstrap.rs` 显式构造并作为受管依赖注入，禁止使用全局 `OnceLock<Pool>` / `lazy_static!` 隐式持有数据库连接。
- SQLite 显式开启 `WAL`、`foreign_keys = ON` 与合理 `busy_timeout`；异步运行时（`tokio`）中使用 `rusqlite` 等同步驱动时，阻塞查询必须移交 `tokio::task::spawn_blocking`，禁止阻塞异步执行器线程。

## 2. 显式事务边界与零 panic 映射

- **编排层（`*-workflow`）通过窄 `trait` 界定事务边界**，仓储（`*-db`）只做参数化 SQL 与强类型错误映射（返回 `Result<T, DbError>`，使用 `thiserror`），严禁在生产路径使用 `.unwrap()` / `.expect()`。
- 所有 SQL 使用参数绑定（`?1` / `$1`）或 `sqlx` 编译期检查查询，严禁 `format!` 拼接用户输入值。
- 写路径提交失败时必须确保事务自动 Drop 回滚，外部文件写入采用同目录临时文件 + `sync_all` + 原子 `rename`。

## 3. Schema 迁移与测试隔离

- 迁移脚本以有序 SQL 文件纳入 Git（如 `migrations/0001_init.sql`，配合 `sqlx migrate` 或显式版本表），禁止启动时执行未授权破坏性 DDL。
- 仓储集成测试使用临时目录或独立隔离库，至少验证：正常写入与新连接回读、冲突/唯一约束拒绝、写入中途故障回滚。
