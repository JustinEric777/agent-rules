# 可复用 PostgreSQL DB 模块规范

## 1. 范围

本文描述一个可复用 PostgreSQL `db/` 模块模式，来源是通用数据库层参考实现。用于新项目时，保留模块边界、初始化契约和安全规则；业务表、字段名、向量维度和 repository 方法必须按新项目的领域模型重新设计。

本 skill 只聚焦 `db/`。理解和复用数据库层时，不应要求非 db 层实现参与。

先遵循目标项目现有的 schema 主源契约：

- `models`：SQLAlchemy models 与 initializer 是当前 schema 主源，不要求长期保留 migrations。
- `migrations`：migration SQL 是部署主源，models 仍需与运行时查询契约一致。
- `hybrid`：models 与 migrations 都是受维护契约，必须保持一致。

不要为了满足通用目录模板而给明确采用 `models` 的项目创建空 migrations。

## 2. 模块结构

推荐结构：

```text
configs/db.yaml
db/
├── __init__.py
├── config.py
├── connection.py
├── identifiers.py
├── init.py
├── postgres_service.py
├── schema.py
├── migrations/                         # migrations/hybrid 模式需要
│   ├── README.md
│   └── 001_initial.sql
├── models/
│   ├── __init__.py
│   ├── base.py
│   └── <table>.py
└── repositories/
    ├── __init__.py
    └── <domain>_repository.py
```

职责划分：

| 模块 | 职责 |
|---|---|
| `configs/db.yaml` | 面向环境的数据库配置：DSN env、备用 host/port/database/user、password env、pool、timeout、schema、本地服务选项和启动开关。 |
| `db/config.py` | 解析为不可变 `PostgresConfig`；归一化 pool/timeout；推导 DSN target；校验 schema 标识符。 |
| `db/postgres_service.py` | 可选本地 PostgreSQL 启动：检查端口、启动本地 `pg_ctl`、在缺失时创建目标 database。 |
| `db/connection.py` | 持有 raw pool、SQLAlchemy engine、session factory 和生命周期清理。 |
| `db/identifiers.py` | 在 SQL 拼接前校验动态 PostgreSQL identifier。 |
| `db/init.py` | 可选的启动初始化薄适配：读取配置、检查初始化开关、调用 db initializer。 |
| `db/schema.py` | 负责 extension 创建、schema 创建、`Base.metadata.create_all()` 和建表后的通用修复。 |
| `db/models/` | SQLAlchemy declarative models，一表一文件。 |
| `db/migrations/` | migrations/hybrid 模式下可审查的生产或手动初始化 SQL，以及 schema 演进记录。 |
| `db/repositories/` | Raw SQL 或 ORM 数据访问 API；不解析连接，不建表。 |

## 3. 配置规则

使用类似 `PostgresConfig` 的统一解析结果：

- 必需运行时字段：`dsn`、`connect_timeout`、`pool_min_size`、`pool_max_size`。
- 常用派生字段：`postgres_host`、`postgres_port`、`postgres_database`。
- 可选 schema 字段：除非项目需要多 schema，默认使用 `public`。
- 启动开关：`auto_create_tables`、`validate_schema`。
- 可选本地服务字段：`auto_start_service`、`service_pg_ctl_path`、`service_data_dir`、`service_log_file`、`service_start_timeout`、`service_owner`、`service_stop_on_shutdown`。

DSN 优先级：

1. `postgres.dsn_env` 指定的环境变量。
2. 显式 `postgres.dsn`。
3. 由 YAML 值拼接：user、password env/password、host、port、database。

归一化规则：

- 限制 `connect_timeout >= 1`。
- 限制 `pool.min_size >= 0`。
- 限制 `pool.max_size >= 1`。
- 如果 min 大于 max，将 min 调整为 max。
- 解析 DSN 得到 host、port、database，供服务检测和 database 创建使用。

可迁移性规则：

- 在新项目中，用目标项目自己的配置机制替换参考实现的配置读取。
- 保持 `load_postgres_config(raw: dict)` 纯粹、可测试，避免依赖应用启动。

## 4. 连接规则

保留两类连接方式，并明确所有权：

- `PostgresPool`：供 raw SQL 和 repositories 使用。
- SQLAlchemy engine/session：供 ORM 建表和面向 ORM 的写入使用。

推荐保留的 engine 规则：

- 将 `postgresql://` 和 `postgres://` 转为 `postgresql+psycopg://`。
- 使用 `pool_pre_ping=True`。
- 使用 `pool_size=pool_min_size`。
- 使用 `max_overflow=max(0, pool_max_size - pool_min_size)`。
- 使用 `connect_args={"connect_timeout": connect_timeout}`。
- 使用 `sessionmaker(..., expire_on_commit=False)`。
- 提供 `session_scope()`：成功时 commit，异常时 rollback，最后始终 close。

生命周期规则：

- 提供 `close_postgres_pool()` 清理 raw pool。
- 提供 `dispose_engine()` 清理 SQLAlchemy engine。
- 不要在 db 连接层之外临时创建 engine 或 pool。

## 5. 本地 PostgreSQL 服务规则

本地服务启动必须是可选能力。它适合开发机和单机部署，但不应成为托管 PostgreSQL 的前置条件。

规则：

- 如果配置端口已经打开，直接返回。
- 只有 `auto_start_service=true` 时才自动启动。
- 自动启动只支持本机 host：`localhost`、`127.0.0.1`、`::1`。
- 相对 `data_dir` 和 `log_file` 从项目根目录解析。
- 启动前校验 `pg_ctl` 和 data directory 存在。
- 如果当前进程以 root 运行，使用 `runuser` 切换到非 root service owner。
- 仅当目标 database 缺失时，连接 maintenance database `postgres` 创建。
- 只有服务由当前进程启动，且 `stop_on_shutdown=true` 时，才在退出时停止。

新项目规则：

- 如果不需要本地服务自动启动，可以省略 `postgres_service.py`，但 `initialize_database()` 仍应独立于应用启动。

## 6. Schema 初始化规则

`initialize_database(config)` 应是创建数据库前置条件的唯一入口：

1. 解析配置。
2. 如果支持本地服务启动，确保 PostgreSQL/database 可用。
3. 构建或获取 engine。
4. 创建必需 extensions，例如仅在启用 pgvector 时执行 `CREATE EXTENSION IF NOT EXISTS vector`。
5. 创建配置的 schemas，通常只有 `public`。
6. 运行 `Base.metadata.create_all(engine)`。
7. 应用共享的建表后兼容修复，例如为 raw SQL insert 补齐 `created_at`、`updated_at` 的 DB-side `now()` defaults。

启动初始化适配规则：

- 可选提供 `db/init.py` 或等价薄适配，供应用启动阶段调用。
- 薄适配只做配置读取、初始化开关判断、异常记录和调用 `initialize_database()`。
- 不要在薄适配里写 `CREATE TABLE`、`ALTER TABLE`、`CREATE INDEX`、constraint rewrite 或 repository 写入。
- 是否初始化失败即中断启动，应由配置或调用方策略明确；不要吞掉未知异常后继续运行。

Identifier 规则：

- 所有动态 schema name 必须先校验再使用。
- 推荐使用小而明确的正则，例如 `^[a-zA-Z_][a-zA-Z0-9_]*$`。
- 如果确实需要动态 table name，也必须用同样规则校验；能避免动态表名时优先避免。

建表后兼容性修补规则：

- `create_all()` 只能创建缺失对象，不能替代完整 schema migration。
- 当已部署环境可能存在旧结构时，在 `create_all()` 后运行幂等兼容修补。
- 修补前先用 `information_schema`、`pg_catalog.pg_constraint`、`pg_catalog.pg_index` 或同等方式确认当前结构。
- 只使用安全、可重复执行的语义，例如 `ADD COLUMN IF NOT EXISTS`、`DROP CONSTRAINT IF EXISTS`、`CREATE INDEX IF NOT EXISTS`。
- 复杂 constraint 或 primary key 改写必须先确认依赖列、唯一性和外键 readiness，避免半迁移状态。
- 兼容性修补应与 `db/migrations/NNN_*.sql` 保持同一语义；代码负责启动时兜底，migration 负责可审查和生产手动执行。
- 破坏性迁移、数据重写或长时间锁表操作不应隐藏在自动初始化里。

## 7. 数据库初始化契约

初始化是 db 模块契约的一部分，不是应用启动里的偶然副作用。

必需属性：

- 幂等：重复初始化不能意外删除、truncate、重写或回填业务数据。
- 集中：只有 `db/schema.py` 或等价 db 层 initializer 创建 extensions、schemas 和 tables。
- 显式：每个步骤都应在代码中可见，并能在 migration SQL 中审查。
- 默认安全：本地服务自动启动和 database 自动创建必须由配置显式启用。
- 快速失败：必需 extension/schema/table 创建失败时，应暴露错误，不要带着半初始化状态继续运行。

推荐初始化顺序：

1. 加载并校验配置。
2. 如果启用，检查或启动本地 PostgreSQL。
3. 如果启用，从 maintenance database 创建缺失的目标 database。
4. 创建 SQLAlchemy engine。
5. 使用 `CREATE EXTENSION IF NOT EXISTS` 创建必需 extensions。
6. 使用 `CREATE SCHEMA IF NOT EXISTS` 创建配置 schemas。
7. 通过 `db.models` 导入所有 models。
8. 运行 `Base.metadata.create_all(engine)`。
9. 应用建表后通用兼容修复，例如 DB-side timestamp defaults。
10. 可选运行验证查询，确认必需 tables/extensions 存在。

不要：

- 在 repositories 中放 `CREATE TABLE`。
- 让非 db 模块直接建表。
- 在正常启动时 drop 或 recreate tables。
- 把破坏性 migrations 隐藏在 `auto_create_tables` 后面。
- 把 `create_all()` 当成完整 migration framework；它只负责创建缺失对象。

当项目需要历史 schema 演进时，选择其中一种：

- 小项目使用 `db/migrations/` 下的轻量 SQL 文件。
- 大项目使用 Alembic revisions。

无论哪种方式，models 和 migrations 都必须保持语义一致。

## 8. 数据存储契约

新增表之前，先定义哪些数据进入 PostgreSQL，哪些数据留在外部存储。

默认存入 PostgreSQL：

- 需要查询、过滤、join 或 review 的稳定结构化实体。
- 用于 ranking、search、review、dashboard 或 audit 的派生 metadata。
- 人工标签、review actions、decisions 和 notes。
- run status、run summaries、metrics 和可复现实验 snapshots。
- 属于可查询业务状态的小型 JSON payloads。
- 当 pgvector recall 是产品能力时，存 vector embeddings。
- 文件引用：relative path、URI、hash、dimensions、status、source、version 和 timestamps。

默认不存入 PostgreSQL：

- 原始图片、视频、大型二进制 blob、模型权重、生成缓存和临时文件。
- 更适合重新生成的 artifacts。
- secrets、API tokens、credentials 或环境相关绝对路径。
- 大日志；必要时只保存 status、summary 和有界 log tail。

不同数据类型的存储策略：

| 数据类型 | 推荐策略 |
|---|---|
| 长期资产 | 按稳定 id 或唯一 path/hash upsert。 |
| 派生 metadata | 按 parent id 和 metadata version upsert。 |
| Embeddings | 按 parent id、embedding version 和 view key upsert。 |
| 人工 labels/actions | 按自然目标键 upsert，刷新时保留人工决策。 |
| 可替换数据集 | 使用 build/version 字段和状态机，完成后事务化激活。 |
| Run state | upsert run 行，再更新 status/progress 字段。 |
| DB queue | 用 queued/running/cancelled/stale 等状态和行级锁抢占任务。 |
| Run-scoped snapshots | 在一个 transaction 中替换同一 `run_id` 的所有行，或用不可变 snapshot ids append。 |
| Metrics | 按 run id 和 dimension key upsert。 |
| Audit history | timeline 重要时 append-only；否则保存 latest state 加 summary。 |

关键设计规则：

- 使用可重新计算或可追溯到源数据的稳定 ids。
- 当数据可能需要 review 或 recovery 时，使用 `status` 字段表达软生命周期。
- 当 deduplication、cache invalidation 或 reproducibility 重要时，存 `file_hash` 或 content hash。
- 如果 ingestion 会改写位置，分开保存 original data path 和 normalized storage path。
- 对可重算派生数据增加 `metadata_version`、`embedding_version` 或 `schema_version`。
- 不要把高频过滤字段只塞进 JSONB；把它们提升为 typed columns，完整 payload 可继续保留在 JSONB。
- JSONB 适合灵活 payload，但要控制大小，避免保存完整原始 artifacts。
- 为 raw SQL insert 可能省略的 audit timestamps 提供 DB-side defaults。

### 可替换数据集与索引

当一批数据可以离线重建、批量刷新或需要无中断替换时，使用版本化激活模式：

- 表中保存 `build_version`、`data_version` 或同等版本字段。
- 当前可用数据使用 `active` 状态，新构建数据先写入 `building` 状态。
- 依赖表的 foreign key 包含 parent id 和 version，避免不同版本数据交叉引用。
- 新版本写入完成并验证通过后，在一个 transaction 内把旧 active 标为 inactive，再把新版本切为 active。
- 不要在新版本构建前删除旧 active 数据。
- inactive 数据可以按保留策略异步清理，但清理逻辑要有明确范围。
- 如果同一业务 key 同时存在多个版本，所有读取 active 数据的 query 都必须显式过滤状态或版本。

### 持久化运行状态与数据库内队列

当 PostgreSQL 承担运行状态或轻量队列职责时：

- 用 typed columns 保存 `status`、`queued_at`、`started_at`、`finished_at`、`cancel_requested`、`processed_count`、`total_count`、`stage`、`current_item_id` 等高频字段。
- 用 JSONB 保存可变的 `progress_detail`、配置快照、错误摘要或有界诊断信息。
- 任务抢占必须在 transaction 中完成；并发 worker 场景优先使用 `FOR UPDATE SKIP LOCKED`。
- 取消不应直接删除运行行，优先设置 cancel flag，让执行方安全收敛状态。
- 启动恢复时应能把长时间停留在 running 的行标记为 stale、failed 或重新排队，策略必须显式。
- 状态变更和进度更新应返回受影响行数或可检查结果，避免调用方误以为写入成功。

### 人工数据与派生数据隔离

任何会被自动重算的数据，都应和人工输入分开保存：

- 人工 labels、notes、review actions、decisions 使用独立表或独立字段，并以自然目标键 upsert。
- 派生 metadata、embeddings、analysis results 可按版本覆盖，但不能覆盖人工字段。
- 自动导入长期资产时，若 path/hash 已存在，应明确哪些字段允许刷新，哪些人工字段必须保留。
- 审核动作建议保存 actor、action type、target key、scope、payload 和审计时间。
- 当同一动作有全局范围与 run 范围差异时，用显式 scope 字段表达，不要通过空值隐式区分。

### 健康检查与覆盖率查询

repository 可以提供只读健康查询，帮助调用方判断数据是否可用：

- 基础实体数量、metadata 数量、embedding 数量是否一致。
- 每类必需派生数据是否覆盖所有 active 或 enabled 实体。
- pgvector index 是否存在，embedding 维度和查询 operator 是否匹配。
- 按分组、状态或版本聚合缺失数据，返回 warnings 而不是只返回布尔值。
- 列表查询可以使用 `EXISTS` 生成 `has_metadata`、`has_embedding`、`has_label` 等覆盖标记，便于上层做修复入口。

事务规则：

- repository 方法要么让数据库进入一致状态，要么 rollback。
- replace-by-run 操作使用一个 transaction：删除逻辑范围内旧行、插入新行、更新 summary state，再 commit。
- bulk upsert 按逻辑批次 commit，不要每行 commit。
- 人工 review actions 优先使用唯一约束和 `ON CONFLICT DO UPDATE`。
- 不要静默吞掉写入失败；返回 counts 或抛出异常。
- build/version activation、run claim、cancel request 和进度更新都必须在明确 transaction 边界内完成。

## 9. Model 规则

Base model：

- 使用单一 SQLAlchemy `DeclarativeBase`。
- 在 `Base` 上提供 `created_at` 和 `updated_at`。
- 同时使用 Python defaults 和 DB-side `server_default=text("now()")`。
- 如果项目使用 model serialization，可提供 `to_dict()` 和 `from_dict()` 等小工具。

单表规则：

- 每个表一个模型文件：`db/models/<table>.py`。
- 显式设置 `__tablename__`。
- 在 `db/models/__init__.py` 导出每个 model。
- `__table_args__` 聚焦 indexes 和 constraints。
- 除非确实需要，多数表不要设置 per-table schema；默认 `public` 更容易迁移。
- 对跟随父表生命周期的子表使用 `ForeignKey(..., ondelete="CASCADE")`。
- 使用确定性的 index 和 constraint names。

常见 PostgreSQL 字段模式：

| 用途 | SQLAlchemy 模式 |
|---|---|
| 稳定字符串 id | `Column(Text, primary_key=True)` |
| 自增 id | `Column(Integer, primary_key=True, autoincrement=True)` |
| 必填文本且空串兜底 | `Column(Text, nullable=False, server_default=text("''"))` |
| 计数器 | `Column(Integer, nullable=False, server_default=text("0"))` |
| 浮点评分 | `Column(Float)`，必填时加默认值 |
| JSON object | `Column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))` |
| JSON list | `Column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))` |
| Text list | `Column(ARRAY(Text), nullable=False, server_default=text("'{}'"))` |
| Timestamp | `Column(DateTime(timezone=True), server_default=text("now()"))` |

可选 pgvector：

- 只有需要 vector search 时才增加 `CREATE EXTENSION IF NOT EXISTS vector`。
- 只有启用 pgvector 的项目才使用 `pgvector.sqlalchemy.Vector(<dimension>)`。
- model、migration、insert code、query code 的维度必须一致。
- nearest-neighbor search 重要时使用 HNSW indexes。
- 明确选择 operator class：
  - `vector_l2_ops` 用于 L2 distance。
  - `vector_cosine_ops` 用于 cosine similarity。

## 10. Migration 规则

`db/migrations/` 保存人可审查、生产可手动执行的 SQL。

规则：

- SQLAlchemy models 和 migration SQL 必须语义一致。
- 不要重写已发布 migrations；新增下一个编号文件。
- 必需 extensions 使用 `CREATE EXTENSION IF NOT EXISTS`。
- 初始或轻量当前 schema 使用 `CREATE TABLE IF NOT EXISTS`。
- 使用命名 constraints 和确定性 indexes。
- 为 raw SQL 可能省略的字段提供 DB-side defaults。
- foreign keys、uniqueness constraints、index operator classes 和 vector dimensions 必须与 models 一致。
- 对历史结构的兼容迁移使用新的编号文件记录，不要只把兼容修补写在代码里。
- 与自动初始化共存的 migration 必须保持幂等，避免手动执行和启动初始化互相冲突。

Migration README 应说明：

- 每个 migration file 负责什么。
- 历史 migrations 是否 append-only。
- Alembic 是刻意延后还是已经采用。

## 11. Repository 规则

Repositories 只负责数据访问，不负责配置或生命周期。

规则：

- Constructor 接收 `PostgresPool` 和已经校验过的 schema identifiers。
- 不要在 repositories 中解析 DSN、创建 pools 或初始化 tables。
- 所有业务值使用参数绑定。
- 只有已校验 identifiers，例如 schema names，才允许插入 SQL 文本。
- raw SQL 写入后显式 commit。
- JSON payload 用 `json.dumps(..., ensure_ascii=False)` 转换，并写为 `%s::jsonb`。
- vector search 绑定 vector literals，并用 `%s::vector` cast。
- query-local pgvector options，例如 `SET LOCAL hnsw.ef_search = <int>`，应紧贴 vector query 之前设置。
- 任何进入 SQL 文本的非参数值都必须先规范化和校验；例如 schema name 用 identifier 校验，HNSW 搜索参数先转为受限整数。
- 可替换数据集的 repository 应暴露写入 building 版本、激活版本、清理 inactive 版本和健康检查等边界清晰的方法。
- DB queue repository 应把 claim、progress update、cancel request、stale marking 做成独立方法，且每个方法的状态转移条件必须写在 SQL where 条件中。

避免：

- 用 f-string 拼接用户值构建 SQL。
- 让 repositories 感知应用启动。
- 把 table creation 隐藏在 repositories 中。
- 每个 repository instance 都重复创建 connection pool。

## 12. 新项目适配清单

把本 skill 应用于新项目时：

- 用新项目自己的配置加载器替换参考实现的配置访问。
- 判断是否需要本地 PostgreSQL auto-start；不需要就省略。
- 判断是否需要多个 schemas；除非需要隔离，默认 `public`。
- 写 models 前先定义业务表分组和命名约定。
- 写表前先定义数据存储契约：database rows vs files/object storage，upsert vs append vs replace-by-run。
- 接入应用启动前先定义初始化行为：local service、database creation、extension creation、schema/table creation、validation 和 failure policy。
- 如果需要启动初始化，先实现薄适配，只调用 db initializer，不承载 DDL。
- 如果已有旧部署，补充幂等兼容修补和对应 migration SQL。
- 如果有可替换索引或派生数据集，设计 build/version 与激活状态字段。
- 如果数据库承担运行状态或队列，设计 typed progress/cancel 字段和并发 claim 语义。
- 如果同时存在人工输入和自动派生结果，先分清保存边界，避免刷新派生数据覆盖人工数据。
- 每个表创建一个 SQLAlchemy model 文件。
- 从 `db/models/__init__.py` 导出所有 models。
- 按同一 model contract 编写 `db/migrations/001_initial.sql`。
- 只为真实 query/write 场景增加 repository classes。
- 添加聚焦测试：config parsing、identifier validation、model import coverage、schema initialization、repository SQL。
- 如果 CI 没有 PostgreSQL，保留 config/model metadata 的纯单测，并把 DB smoke tests 放到本地或 integration CI。

## 13. 初始化与存储审查清单

接受 db 模块变更前检查：

- `configs/db.yaml` 或等价配置描述了 DSN、pool、timeout、startup、schema 和可选 service 行为。
- `load_postgres_config(raw)` 不启动应用也能测试。
- `initialize_database()` 连续运行两次不会改变已有数据。
- 启动初始化薄适配没有直接执行 DDL 或 repository 写入。
- 必需 extensions 在依赖它们的 tables 之前创建。
- 旧 schema 兼容修补先探测结构再修改，并且有对应 migration 记录。
- 每个 model 都在 `db/models/__init__.py` 导入。
- 每条 raw SQL insert 路径都有 omitted timestamps 的 DB defaults。
- migration SQL 与 model 的 nullability、defaults、constraints、foreign keys、indexes 和 vector dimensions 一致。
- repository writes 对每个逻辑操作使用一个一致 transaction。
- 可替换数据集不会在新版本构建完成前破坏 active 数据。
- 队列 claim、cancel 和 stale marking 的状态转移条件清晰，并支持并发安全。
- 人工 labels/actions 与派生 metadata/embeddings 分离，自动刷新不会覆盖人工决策。
- 关键 repository 有数据健康或覆盖率查询，能发现 metadata、embedding、index 缺失。
- 长期资产、labels、run snapshots、metrics、vectors 和 files 都有明确存储策略。
- 大型 binaries、secrets、logs 和可重建 caches 默认不存 PostgreSQL，除非有经过审查的例外。
- 测试或 smoke checks 覆盖 config parsing、model metadata、initialization，以及至少一个代表性 repository write/read。

## 14. 完整 PostgreSQL 布局的静态检查

使用本 skill 自带的验证脚本，不绑定任何项目测试路径：

```bash
python "$HOME"/.agents/skills/python-db-engineering/scripts/validate_db_module.py \
  --project-root . --schema-source auto
```

目标项目明确启用 pgvector 时，增加向量相关检查：

```bash
python "$HOME"/.agents/skills/python-db-engineering/scripts/validate_db_module.py \
  --project-root . --schema-source models --require-pgvector
```

该脚本是静态、通用验证：检查 db 模块结构、配置文件存在性、model 导出覆盖、所选 schema 主源信号、repository 反模式、初始化入口和可选 pgvector 声明。`auto` 在 migrations 目录存在时选择 `hybrid`，否则选择 `models`。它不导入目标应用，也不要求 PostgreSQL 可用。

当真实数据库可用时，PostgreSQL smoke test 应在目标项目中按自己的配置加载方式实现。通用契约是：

```bash
python -c "from db.schema import initialize_database; initialize_database(); print('database initialized')"
```

只有当目标项目的 `initialize_database()` 支持不经应用 bootstrap 直接调用时，才使用这类 smoke command。
