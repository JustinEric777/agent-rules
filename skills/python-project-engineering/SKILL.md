---
name: python-project-engineering
description: "Python 工程空仓 init、存量只读 audit、渐进 plan/apply、SQLite/PostgreSQL 适配及架构评审时使用。普通局部修复不初始化。"
license: MIT
---

# Python 工程架构、初始化、对齐与数据库规范

工具调用使用本 Skill 绝对路径（Linux Python 3.11–3.13，验证基线 3.12）。**存量仓库未指定模式时默认仅执行只读 `audit`，严禁对已有项目运行 `init_project.py`。** 局部小修按项目根 `AGENTS.md` 执行。

## 按模式按需读取（禁止一上来全读）

| 模式 | 默认动作与仅需读取 |
|---|---|
| `init`（仅空仓） | 读 [执行入口](references/entrypoints.md)；首次写入前先向用户确认 Codex 模型与推理强度（推荐 `gpt-6.3-astra` + `high` 写入 `.codex/config.toml`、沿用用户配置或自定义；预演/脚本直跑不触发） |
| `audit`（默认只读） | 直接运行 `scripts/audit.py`，仅出现边界争议时读 [领域边界](references/module-boundaries.md) |
| `plan` / `apply` | 读 [实现清单](references/engineering.md) 与 [领域边界](references/module-boundaries.md)，按需查同级 `engineering-workspace` 对应单篇 |
| `db`（SQLite/PG） | 读 [Python DB 适配](references/db-python.md) 与同级 [通用数据库设计](../engineering-workspace/references/database-design.md) |
| `develop`（日常） | 按改动只读对应篇：[分层](references/architecture.md) · [代码设计](references/code-design.md) · [风格](references/coding-style.md) · [版本](assets/VERSION) |

## 核心命令与边界

1. **`init`（空仓）**：`python3 -B <本Skill>/scripts/init_project.py --target "$PWD" --name orders --python 3.12 --layout root --features cli,workflow --dry-run`，核对后去掉 `--dry-run`。支持 `api`/`fastapi`/`server` 及内置 `sqlite`/`postgresql`（来自 `assets/db/`），同步生成 `Makefile` 与 `[tool.mypy]`/`[tool.pyright]`。需要 Plan 协作时再调用同级 [engineering-workspace](../engineering-workspace/SKILL.md)。
2. **`audit`（存量只读）**：`python3 -I -B <本Skill>/scripts/audit.py --target "$PWD"`（配全 `tool.engineering.allowed` 后加 `--check`）。不启动应用、不导入目标模块、不写报告。
3. **`plan` / `apply`（存量迁移）**：`plan` 在 `plan/active/` 记录单条业务链契约基线、验收与回退；`apply` 仅按明确授权逐链迁移，保留未授权变更的公开入口/退出码/契约，异常即停并仅恢复本轮改动。
4. **`db` 校验**：完整 PostgreSQL ORM/仓储布局可运行 `python3 -I -B <本Skill>/scripts/validate_db_module.py --project-root . --schema-source auto`（启用 pgvector 加 `--require-pgvector`）。
5. **自测**：`tests/check.py scaffold`、`tests/boundaries.py`、`tests/order_sample.py`（隔离合成订单夹具，禁复制进普通项目）、`tests/alignment.py`、`tests/skills.py`、`pytest tests/test_validate_db_module.py`。
