# Go 存储与数据库工程规范

本规范取代为 Go 单独拆设数据库 Skill 的重型模式，聚焦连接、事务、仓储、迁移与测试隔离的最小硬约束。

## 1. 单点驱动所有权与连接池

- 数据库驱动（如 `database/sql`、`github.com/jackc/pgx/v5`、`modernc.org/sqlite`、`github.com/mattn/go-sqlite3`）**只允许在 `internal/db` 导入**，通过 `dag_test.go` 的 `singleOwnerExternal` 静态门禁强制锁定。
- 连接池在 `internal/bootstrap/bootstrap.go` 显式创建并通过 `app.go` 在优雅停机阶段调用 `Close()` 释放，严禁使用包级全局 `var DB *sql.DB` 或在 `init()` 中打开连接。
- 必须显式配置 `SetMaxOpenConns`、`SetMaxIdleConns`、`SetConnMaxLifetime`（SQLite 写连接限制单写者 + `PRAGMA journal_mode=WAL` + `busy_timeout` + `foreign_keys=ON`）。

## 2. 显式 `context.Context` 与事务边界

- 所有 DB 读写方法第一参数必须为 `ctx context.Context`，遵循超时与取消传播。
- **用例层（`internal/workflow`）界定事务边界**，通过窄接口（如 `TxManager.WithinTx(ctx, fn)`）协调同一用例内的多步写入；仓储（`internal/db`）只负责参数化 SQL 与行映射，不擅自嵌套或静默吞掉 `Rollback()` 错误。
- 所有 SQL 一律使用占位符参数绑定（`?` 或 `$1`），严禁 `fmt.Sprintf` 拼接用户输入值。

## 3. Schema 迁移与唯一写入归属

- 推荐以有序 SQL 文件管理迁移（如 `goose` 或 `golang-migrate`），迁移脚本纳入 Git 版本控制；业务代码启动时不隐式执行破坏性 `DROP`/`ALTER`。
- 每张表归唯一领域拥有；跨域数据聚合在 `internal/workflow` 编排，禁止从他域直写私有表。

## 4. 验证要求

- 对写路径至少覆盖：正常写入与新连接回读、唯一约束/冲突保护、事务中途注入失败后的完整回滚。
- 单元测试使用 `t.TempDir()` 隔离临时 SQLite 文件或独立测试库，禁止污染本地开发数据文件。
