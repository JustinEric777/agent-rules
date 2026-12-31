---
name: engineering-workspace
description: "任意语言仓接入、升级、修复、导出本地 Plan/Session 工作区或查跨语言通用基线时使用。语言专属骨架与门禁交给对应语言 Skill。"
---

# 跨语言工程工作区与通用基线

工具调用使用本 Skill 绝对路径（Linux Python 3.11–3.13，仅标准库）。**不要一次性全读所有参考文档，按本次任务只读对应单篇：**

| 本次任务 | 仅需读取 |
|---|---|
| 接入、升级、补缺、导出或备份恢复 `plan/` | [版本](assets/VERSION) · [工作区维护](references/workspace.md) |
| 跨语言分层与四栈同构 | [分层总览](references/architecture.md) |
| 通用 DDD、合理化抽象与模式取舍 | [代码设计](references/code-design.md) |
| 通用数据库选型、存储边界、队列与事务 | [数据库设计](references/database-design.md) |
| 交付判级、统一 `Makefile` 与 LSP/CLI 边界 | [协作清单](references/engineering.md) |
| 资源/并发、契约、可观测、安全、验证专项 | 按命中读：[资源](references/resource-lifecycle.md) · [契约](references/contracts-and-migrations.md) · [可观测](references/observability.md) · [安全](references/security-baseline.md) · [验证](references/verification.md) |

## 工作区操作要点

1. **首次接入**：在含 `README.md`/`AGENTS.md`/`pyproject.toml`/`go.mod`/`Cargo.toml`/`package.json`/`Makefile` 的项目根先预览 `python3 -I -B <本Skill>/scripts/init_workspace.py --target "$PWD" --dry-run`，核对后去掉 `--dry-run`。纯 `go.mod`/`Cargo.toml` 自动选用 `--profile general`（仅 `plan`+`session`）；Python 仓额外安装同级同版 `python-project-engineering` 的 `inspect_project.py`。
2. **日常检查与维护**：已接入 `1.0.0` 仓使用 `python3 -I -B plan/tools/workspace.py {status,check,upgrade,repair,export}`（`status`/`check` 离线运行）。
3. **升级窗口**：`1.0.0` 支持从 `0.7.0` 单跳升级（`init_workspace.py --target "$PWD" --upgrade --dry-run`），更早版本见[工作区维护](references/workspace.md)。仅维护工作区时只写 `plan/`，禁止改业务源码、根 `AGENTS.md` 或历史任务。
4. **自测**：`python3 -B tests/check.py workspace`、`python3 -B tests/upgrade.py /已冻结0.7.0导出`。
