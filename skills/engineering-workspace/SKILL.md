---
name: engineering-workspace
description: "在任意语言仓库（Python、Go、Rust、前端或多语言）明确接入、升级、修复、导出或恢复本地 Plan/Session 工作区，以及查阅跨语言通用工程基线（可观测性、安全、契约、资源生命周期、验证分级）时使用。语言专属骨架与架构检查分别交给对应语言 Skill。"
---

# 跨语言工程工作区与通用基线

从本 Skill 根读取 [版本](assets/VERSION)、[跨语言分层总览](references/architecture.md)、[协作与交付清单](references/engineering.md)与[本地工作区维护](references/workspace.md)。调用工具采用本 Skill 的绝对路径，运行环境为 Linux Python 3.11 至 3.13（仅用标准库）。

## 何时使用

- 在已有项目根（含 `README.md`、`AGENTS.md`、`pyproject.toml`、`go.mod`、`Cargo.toml`、`package.json` 或 `Makefile`）仅接入、升级、补缺、导出或从备份恢复本地 `plan/` 工作区。
- 查阅跨语言通用工程基线：[资源生命周期](references/resource-lifecycle.md)、[公开契约与历史迁移](references/contracts-and-migrations.md)、[定向验证](references/verification.md)、[可观测性](references/observability.md)、[安全基线](references/security-baseline.md)。
- 语言专属骨架与深度检查不在此 Skill 中执行：Python 交给同级 `python-project-scaffold` / `python-project-alignment` / `python-db-engineering`，Go 交给 `go-project-engineering`，Rust 交给 `rust-project-engineering`，前端交给项目选装 `frontend-engineering`。

## 工作区初始化、升级与恢复

1. **首次接入**：在目标项目根先预览 `python3 -I -B <本Skill>/scripts/init_workspace.py --target "$PWD" --dry-run`，核对 `add`、`keep`、`update`、`conflict`、`protected`、`version` 后去掉 `--dry-run`。
   - `--profile auto`（默认）：纯 `go.mod` / `Cargo.toml` 仓自动选用 `general`（仅 `plan` + `session`）；Python 仓选用 `python`（额外包含从同级同版 `python-project-scaffold` 读取的 `dependency-check` 检查器）。
   - Go / Rust / 前端 / 混合仓可显式传 `--profile general`。
2. **本地只读检查与维护**：已接入项目优先在项目根运行 `python3 -I -B plan/tools/workspace.py status`、`check`、`upgrade --dry-run`、`repair --dry-run` 或 `export --target /独立空目录 --dry-run`。`status` 与 `check` 离线运行，不依赖共享 Skill。
3. **升级窗口**：当前 `0.8.0` 仅支持从已登记的 `0.7.0` 直接升级（`0.7.0` 项目原有的 `plan/tools/workspace.py` 可通过同级 `python-project-scaffold/scripts/init_workspace.py` 薄转发桩直接升级到 `0.8.0`，升级后自动切换为直接指向 `engineering-workspace`）。更早版本见[本地工作区维护](references/workspace.md)。
4. **严格边界**：仅接入或维护工作区时只写 `plan/`，禁止改动产品源码、依赖、根 `AGENTS.md`、Git 策略或历史任务。未获授权不自动升级既有项目。

## 自测入口

在规则仓或本 Skill 目录按需运行：
- `python3 -B tests/check.py workspace`（覆盖 Python 与 Go/Rust `general` 配置、冲突、补缺、离线导出、备份恢复与注入故障）
- `python3 -B tests/upgrade.py /已冻结的0.7.0空白导出目录`（覆盖双能力集直接升级、旧 `workspace.py` 经薄桥接直升与回退验证）
