# Python 数据库驱动适配与静态校验

通用数据库选型、存储边界、Schema 主源契约、事务与回滚、可替换数据集、DB 队列及人工与派生隔离原则，统一以同级 [跨语言数据库与存储设计基线](../../engineering-workspace/references/database-design.md) 为唯一来源。本文件只保留 Python 专属驱动写法、最小样例与静态检查器说明。

## 1. 最小标准样例（`assets/db/`）

`init_project.py --features ...,sqlite` 或 `postgresql` 会直接从本 Skill 内的 `assets/db/{sqlite,postgresql}/` 复制 4 个文件（`connection.py`、`repository.py`、`schema.py`、`schema.sql`），两套样例暴露同构的 `Item`、`ItemRepository` 与 `initialize_schema` 接口，打包分发时保留 `schema.sql`。

### SQLite（标准库 `sqlite3`）
- 由装配层（`bootstrap.py`）显式传入数据库 `Path`，`db/connection.py` 负责打开连接、开启外键/WAL/事务上下文与关闭。
- 使用 `TemporaryDirectory` 隔离测试：验证重复初始化幂等、含单引号值回读以及重复键/中途异常后的整笔回滚。

### PostgreSQL（`psycopg` 3）
- 连接 DSN 由环境变量或装配层显式注入，使用 Psycopg 3 连接上下文管理提交、回滚与关闭；动态标识符仅经驱动 `psycopg.sql.Identifier` 或严格白名单校验。

## 2. 完整 PostgreSQL ORM / 仓储布局（SQLAlchemy 2 + Psycopg 3）

仅当目标项目采用完整 PostgreSQL ORM + 仓储布局时沿用以下 Python 专属约定：
- **目录职责**：`db/{config,connection,identifiers,init,schema}.py`、`db/models/{base,<table>}.py`、`db/repositories/<domain>_repository.py`，`migrations`/`hybrid` 模式另建 `db/migrations/001_*.sql`（`models` 模式不强建空迁移目录）。
- **Engine 与 Session**：将 `postgresql://` / `postgres://` 规范化为 `postgresql+psycopg://`，配置 `pool_pre_ping=True`、`pool_size`、`max_overflow`、`connect_args={"connect_timeout": ...}` 与 `sessionmaker(..., expire_on_commit=False)`，提供 `session_scope()` 统一 commit/rollback/close 与 `dispose_engine()` / `close_postgres_pool()` 清理入口。
- **DeclarativeBase**：单一 `DeclarativeBase` 提供 `created_at`/`updated_at`（含 `server_default=text("now()")`）；一表一文件并在 `db/models/__init__.py` 统一导出；JSONB/ARRAY/pgvector 维度与迁移 SQL 保持一致。
- **薄启动适配 `db/init.py`**：仅读取配置开关、记录异常并调用 `initialize_database()`，严禁承载 `CREATE TABLE`/`ALTER TABLE` 或仓储写入。
- **标识符与向量查询**：动态 schema/表名校验正则 `^[a-zA-Z_][a-zA-Z0-9_]*$`；`SET LOCAL hnsw.ef_search = <受限整数>` 紧贴查询前设置，业务值全部用 `%s` 绑定。

## 3. 完整布局静态检查器

仅适用于采用上述完整 PostgreSQL ORM/仓储布局的项目（不导入目标应用、无需连接数据库，不能替代真实事务与回滚测试）：

```bash
python3 -I -B "$HOME/.agents/skills/python-project-engineering/scripts/validate_db_module.py" \
  --project-root . --schema-source auto
# 启用 pgvector 时追加：
python3 -I -B "$HOME/.agents/skills/python-project-engineering/scripts/validate_db_module.py" \
  --project-root . --schema-source models --require-pgvector
```
