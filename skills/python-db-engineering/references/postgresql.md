# PostgreSQL 实现指南

- 连接配置由应用装配传入。已有项目沿用当前驱动、连接池和迁移工具。新项目可从一个直接连接及显式仓储边界开始，按连接生命周期与并发需求选用池。
- 初始化、旧库迁移、扩展安装和服务启动各有自己的入口与授权。参数值使用驱动绑定，动态标识符确有需要时用驱动的标识符组合接口或固定白名单。
- 样例用 Psycopg 3 的连接上下文管理提交、回滚和关闭。它假定已有一个可写、一次性的数据库，`schema.sql` 用于样例初始化。生产迁移顺序和 schema 主源由目标项目维护。

把 [PostgreSQL 样例](../assets/postgresql/) 的四个文件放进目标数据库包，并在采用该示例的项目声明 `psycopg` 依赖。以下假设包名为 `db`。用 `EXAMPLE_DATABASE_DSN` 指定一次性测试库，发布时保留 `schema.sql`。

```python
import os

from db.connection import open_connection
from db.repository import Item, ItemRepository
from db.schema import initialize_schema

with open_connection(os.environ["EXAMPLE_DATABASE_DSN"]) as connection:
    initialize_schema(connection)
    repository = ItemRepository(connection)
    item = Item("example", "Bird's record")
    repository.add(item)
    assert repository.get(item.item_id) == item
```

参考 [PostgreSQL 完整布局](project-db-patterns.md) 中的连接池、迁移和 SQLAlchemy 约定时，按目标项目已选模式使用。随附 `scripts/validate_db_module.py` 针对该完整布局做静态检查，可显式选 `models`、`migrations` 或 `hybrid`，项目使用 pgvector 时才加 `--require-pgvector`。最小样例的验证用实际数据库的读写和回滚。 [原参考来源](source-data.md) · [Psycopg 事务说明](https://www.psycopg.org/psycopg3/docs/basic/transactions.html)
