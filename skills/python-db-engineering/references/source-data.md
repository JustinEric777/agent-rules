# PostgreSQL DB Creator 源数据说明

## 1. 规则边界

本 skill 的源数据是一个通用 PostgreSQL `db/` 模块参考形态，目标是沉淀新项目也能复用的数据库层蓝图。下面的路径只表示可复用模块边界和抽象来源，不表示绑定某个具体项目。不要把非 db 层实现作为本 skill 的核心规则来源。

## 2. 源数据清单

| 源数据 | 路径 | 提炼内容 |
|---|---|---|
| 数据库配置 | `configs/db.yaml` | DSN env、password env、host/port/database/user、pool、connect timeout、service auto-start、schema 默认值、startup flags。 |
| 配置解析 | `db/config.py` | `PostgresConfig` 字段、DSN 优先级、DSN target 解析、pool/timeout clamp、schema identifier 校验、缺失配置处理。 |
| 连接管理 | `db/connection.py` | `PostgresPool`、SQLAlchemy DSN 转换、engine 参数、session factory、`session_scope()`、pool/engine cleanup。 |
| 本地服务 | `db/postgres_service.py` | 可选本地 PostgreSQL auto-start、端口检测、`pg_ctl` 启动、root 切换 service owner、缺失 database 自动创建、进程启动服务的停止规则。 |
| 标识符校验 | `db/identifiers.py` | PostgreSQL identifier 正则和动态 schema/table 拼接前校验。 |
| 启动初始化适配 | `db/init.py` | 应用启动阶段只读取配置、检查初始化开关、调用 db initializer，不直接放置 DDL。 |
| schema 初始化 | `db/schema.py` | `initialize_database()` 顺序、可选 extension 创建、schema 创建、`Base.metadata.create_all()`、timestamp DB default 修复、建表后兼容性修补。 |
| ORM 基类 | `db/models/base.py` | 统一 `Base`、`created_at`、`updated_at`、Python default + server default、`to_dict()`、`from_dict()`。 |
| 模型导出 | `db/models/__init__.py` | 所有模型必须导入导出，保证 `create_all()` 发现表。 |
| 业务模型样例 | `db/models/*.py` | 一表一文件、显式 `__tablename__`、索引/唯一约束、外键 cascade、JSONB、ARRAY、可选 pgvector 字段和 HNSW 索引。 |
| repository 样例 | `db/repositories/*.py` | Raw SQL repository 分层、schema 作为已校验参数、值参数绑定、JSON 序列化、显式 commit、可选 pgvector 查询写法。 |
| migration 说明 | `db/migrations/README.md` | migration 作为可审查 SQL、models 与 SQL 保持一致、已发布 migration 不重写、轻量 SQL 与 Alembic 的取舍。 |
| migration SQL | `db/migrations/001_initial.sql`、`db/migrations/NNN_*.sql` | 字段、默认值、索引、外键、唯一约束、可选 pgvector extension、HNSW operator class 的 SQL 对照样例。 |
| 兼容性迁移 | `db/migrations/NNN_*.sql`、`db/schema.py` | 历史 schema 演进的幂等 SQL、columns/constraints/indexes 探测、代码初始化修补与 migration 文件同步。 |
| 可替换数据集 | `db/models/*.py`、`db/repositories/*.py`、`db/migrations/NNN_*.sql` | build/version 字段、`building -> active -> inactive` 状态、复合主键/外键、事务化激活与延后清理。 |
| 持久化运行状态 | `db/models/*.py`、`db/repositories/*.py`、`db/migrations/NNN_*.sql` | status、progress、cancel flag、queued time、typed counters、detail JSONB、事务内任务抢占。 |
| 数据健康查询 | `db/repositories/*.py` | 行数一致性、metadata 覆盖、embedding 覆盖、索引状态、缺失数据 warnings。 |

## 3. 源数据到规则的映射

### 3.1 配置与连接

来自 `configs/db.yaml`、`db/config.py`、`db/connection.py`：

- DSN 读取顺序是 env -> YAML dsn -> YAML 字段拼接。
- 密码优先读取 `password_env`，避免把密码写死到源码。
- config 层解析出 host、port、database，供本地服务检测和建库使用。
- pool、timeout 在 config 层归一化，connection 层只消费已解析配置。
- raw SQL pool 和 SQLAlchemy engine 分开，但都由 `db/connection.py` 统一持有。

### 3.2 本地 PostgreSQL 可用性

来自 `db/postgres_service.py`：

- 本地 auto-start 是可选能力，不应成为所有新项目的硬依赖。
- 只支持本机 host；远程数据库不可自动启动。
- 缺失 database 可通过 maintenance database 创建。
- 只停止当前进程启动且配置允许停止的服务。

### 3.3 建表与 schema 初始化

来自 `db/init.py`、`db/schema.py`、`db/models/__init__.py`：

- 启动初始化适配只负责读取配置、检查开关和调用 `initialize_database()`，不直接创建 tables、constraints 或 indexes。
- `initialize_database()` 是唯一通用建表入口。
- extension、schema、`create_all()` 和 timestamp default 修复顺序固定。
- 所有模型必须在 `db/models/__init__.py` 导入，否则 `Base.metadata.create_all()` 可能漏表。
- 初始化必须幂等，重复运行只能补齐缺失 extension/schema/table/default，不能清空或重写业务数据。
- 本地 PostgreSQL 启动、缺失 database 创建、extension 创建、schema 创建、table 创建和 post-create 修复属于不同阶段，应在代码和文档中分清。
- 当旧部署可能缺少 columns、constraints 或 indexes 时，post-create 修复必须先探测再修改，并与 migration SQL 保持同一语义。

### 3.4 模型设计

来自 `db/models/base.py`、`db/models/*.py`：

- 一表一文件，模型内声明索引和唯一约束。
- 使用 `Base` 统一审计时间字段。
- 业务 JSON 使用 JSONB，列表可用 JSONB list 或 ARRAY(Text)。
- raw SQL 可能省略的字段应提供 DB-side `server_default`。
- 依赖父表生命周期的子表使用 `ON DELETE CASCADE`。

### 3.5 migration 和 repository

来自 `db/migrations/*.sql`、`db/repositories/*.py`：

- migration SQL 与 models 保持字段、默认值、约束和索引一致。
- repository 不负责配置、连接池创建或建表。
- schema/table identifier 只能在校验后插入 SQL；业务值必须参数绑定。
- JSONB raw SQL 写入使用 `%s::jsonb`。
- 启用 pgvector 时，查询使用 `%s::vector`，并保持模型、migration、查询维度一致。

### 3.6 数据存储策略

来自 `db/models/*.py`、`db/repositories/*.py`、`db/migrations/*.sql`：

- 长期资产表使用稳定 id、路径/hash、status、source、尺寸和审计时间，适合 upsert。
- 自动分析 metadata 将高频查询字段提升为 typed columns，同时保留完整 JSONB payload。
- 人工标签和人工操作使用目标唯一键 upsert，避免重建评估数据时丢失人工决策。
- run 级数据使用 run id 归档状态、摘要和配置快照；run-scoped 明细可按 run id replace 或 append。
- 持久化运行状态使用 typed columns 保存 status、queued time、progress counters、stage、current item 和 cancel flag，动态细节放 JSONB。
- 数据库内队列使用事务和行级锁抢占任务；并发 worker 场景优先使用 `FOR UPDATE SKIP LOCKED`。
- 可替换数据集或索引使用 build/version 字段与 `building -> active -> inactive` 状态，避免新版本构建失败时破坏现有 active 数据。
- 向量表以 parent id + version + view key 建唯一性或主键，保证重算后可覆盖同版本数据。
- repository 可提供健康检查或覆盖率查询，用于发现基础数据、metadata、embeddings 和索引之间的不一致。
- 大文件、原图、模型权重和可再生成缓存不进 PostgreSQL，表中只存路径、hash、状态和摘要。

## 4. 新项目复用注意

- 可以复用模块边界、配置解析、连接生命周期、初始化顺序、model/migration/repository 分层。
- 不要复用参考项目的业务表名作为默认规则；表名、字段、索引和 repository 方法必须由新项目业务决定。
- 如果新项目没有 pgvector，保留 extension 机制但移除 `vector` extension 和 `Vector(...)` 字段规则。
- 如果新项目使用 Alembic，保留“models 与 migration 一致”的原则，把 `db/migrations/*.sql` 替换为 Alembic revision。
