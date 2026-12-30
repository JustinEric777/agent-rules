---
name: python-db-engineering
description: "用于 Python 项目新增或审查 SQLite 或 PostgreSQL 数据库模块，统一连接、事务、schema、仓储和定向验证的代码风格。"
license: MIT
---

# Python 数据库模块

1. 先查目标仓库的数据库引擎、配置入口、schema 主源、事务和数据归属。已有项目沿用其公开接口与迁移契约。新项目依据部署方式、并发写入与运维条件选择一种引擎。
2. 按职责组织代码。连接层持有驱动与事务上下文，schema 由一个权威来源定义，仓储做参数化查询和类型化映射，用例负责业务规则。多条写入组成一个用例时明确事务所有者。采用目标项目已有命名、类型标注和错误映射。
3. 读取所选引擎的参考和样例。两套样例使用同一个 `Item`、`ItemRepository` 和 `initialize_schema` 接口，按目标项目需求移植。
   - SQLite 参见 [实现指南](references/sqlite.md) 和 [标准库样例](assets/sqlite/)。
   - PostgreSQL 参见 [实现指南](references/postgresql.md) 和 [Psycopg 样例](assets/postgresql/)。
4. 用隔离库验证初始化可重跑、参数化读写和失败回滚。涉及已有数据时用代表性旧库副本核对版本与保留行为。交付时注明选用引擎、验证范围和实跑或静态证据。

仅当 PostgreSQL 目标已有对应的 ORM 和配置结构时参考 [扩展模式](references/project-db-patterns.md) 与 [结构校验器](scripts/validate_db_module.py)。其静态结果无法证明 SQLite 行为或任一引擎的事务正确性。新项目只安装所选驱动。普通文案修改不触发数据库工作。

迁移前列旧版本、引用者、重复执行和回退条件。用合成历史库注入中途失败，再以第二连接读取旧值、约束和版本。提交后诊断异常先查事务结果，禁止盲重放。SQLite 通过不能推定 PostgreSQL 锁和并发语义。真实历史副本和在线变更分别授权。
