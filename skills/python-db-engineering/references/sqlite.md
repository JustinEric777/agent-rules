# SQLite 实现指南

- 适用于采用本地文件库的项目。配置层解析并传入数据库路径。连接层用 `sqlite3` 管理打开、事务与关闭，按连接配置外键等设置。覆盖有写入的业务用例时核对实际事务边界。
- 样例用显式事务，重复初始化执行可审查的 `schema.sql`。已有 schema 升级由项目自己的版本和迁移流程处理。需要 WAL 或更早取得写锁时，先确认负载与恢复要求。备份预演在独立副本操作。

把 [SQLite 样例](../assets/sqlite/) 的四个文件放进目标数据库包。以下假设该包名为 `db`，并从目标项目已能导入该包的环境运行。发布时让构建工具保留 `schema.sql`。

```python
from pathlib import Path
from tempfile import TemporaryDirectory

from db.connection import open_connection
from db.repository import Item, ItemRepository
from db.schema import initialize_schema

with TemporaryDirectory() as scratch:
    with open_connection(Path(scratch) / "example.sqlite3") as connection:
        initialize_schema(connection)
        repository = ItemRepository(connection)
        item = Item("example", "Bird's record")
        repository.add(item)
        assert repository.get(item.item_id) == item
```

验收小库的初始化、带引号参数回读与重复键后整笔事务回滚。 [Python sqlite3 事务说明](https://docs.python.org/3/library/sqlite3.html#how-to-use-the-connection-context-manager)
