# Go 数据库驱动与存储适配

通用数据库选型、存储边界、Schema 主源契约、可替换数据集、DB 队列、人工与派生隔离以及回读回滚基线，统一以同级 [跨语言数据库与存储设计基线](../../engineering-workspace/references/database-design.md) 为唯一来源。本文件只保留 Go 专属驱动与惯用法。

## 1. 单点驱动所有权与连接池

- `database/sql`、`github.com/jackc/pgx/v5`、`modernc.org/sqlite`、`github.com/mattn/go-sqlite3` **只允许在 `internal/db` 导入**，并在 `dag_test.go` 的 `singleOwnerExternal` 静态门禁锁定。
- 连接池在 `internal/bootstrap/bootstrap.go` 构造、经 `internal/app/app.go` 停机阶段调用 `Close()`；显式设置 `SetMaxOpenConns`、`SetMaxIdleConns`、`SetConnMaxLifetime`（SQLite 限制单写者并启用 `WAL`、`foreign_keys=ON`、`busy_timeout`）。

## 2. `context.Context`、事务与迁移工具

- 所有 DB 读写方法首参为 `ctx context.Context`；`internal/workflow` 通过消费者侧窄接口（如 `TxManager.WithinTx(ctx, fn)`）界定事务边界，`internal/db` 使用参数绑定（`?`/`$1`）并禁止 `fmt.Sprintf` 拼接业务值。
- 推荐以 `goose` 或 `golang-migrate` 管理纳入 Git 的有序 SQL 迁移文件；单元测试使用 `t.TempDir()` 隔离临时库。
