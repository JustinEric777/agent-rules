---
name: python-project-scaffold
description: "新建 Python 空仓、首次建立骨架或明确接入、升级、修复、导出本地 Plan 工作区时使用。存量业务结构调整交给 python-project-alignment。普通修复不初始化。"
---

# Python 项目与本地协作

从本 Skill 根读取 [版本](assets/VERSION)、[分层规则](references/architecture.md)、[代码设计](references/code-design.md)和[实现清单](references/engineering.md)。调用工具采用本 Skill 的绝对路径。生成器使用 Python 3.11 至 3.13，验证基线为 Linux Python 3.12。先读目标规则并确认目标、最低 Python、布局、首条业务链、数据归属和允许写入范围。

1. **新建**　仅空仓使用 `python -B scripts/init_project.py --target /项目 --name orders --python 3.12 --layout root --features cli,workflow`。先读[执行入口](references/entrypoints.md)。可选 src 布局、sqlite 或 postgresql。纯 HTTP 用 workflow,api 或 workflow,fastapi，双入口追加 cli，仅 FastAPI 需要前台进程才追加 server。数据库样例从相邻 python-db-engineering/assets 读取。每个写入步骤先用 --dry-run，比对 add、keep、update、conflict、missing 后用相同参数执行。
2. **工作区**　新项目生成后或已有仓库明确只接入规则时运行 `python -B scripts/init_workspace.py --target /项目`。默认只补 plan。旧项目先用可信对应工具逐级升级至 0.4.0，再迁至 0.6.0。已有 0.5.0 或 0.5.1 可直接升级至 0.6.0。已有本地维护入口时用 plan/tools/workspace.py 查看和维护。仅工作区模式不运行空仓初始化器，不改产品源码、依赖、根配置或现有计划。见 [版本与恢复](references/workspace.md)。已存在内容先检查差异。
3. **实现**　替换标签示例与测试，只创建本次业务所需模块。在 README 和架构说明写明普通入口与实际职责，按[归属判断](references/module-boundaries.md)与[代码风格](references/coding-style.md)更新 modules、public 和 allowed。三轮合成业务由 tests/order_sample.py 读取 tests/fixtures/orders，仅在隔离测试使用。夹具随 Skill 安装，禁止复制进普通项目。遇到已有业务需要迁移时先审查。
4. **验收**　按目标项目复现成功、典型失败、保存与回滚，默认产品测试已执行架构门禁，避免重复调用。核对 Ruff、依赖及产品测试与 plan/tests 的分离。交付实测命令、证据、未覆盖范围。生成项目运行时不应依赖个人工具目录。

自测入口在 tests 下。按需运行 `python -B tests/check.py scaffold`、`python -B tests/check.py workspace` 、`python -B tests/boundaries.py` 和 `python -B tests/order_sample.py`（同库三轮迭代）。完整自测需要相邻数据库 Skill，及含 uv、setuptools、wheel、pytest、Ruff、FastAPI、httpx 和 Uvicorn 的开发环境。

涉及共享资源、公开接口或遗留数据时分别核对[生命周期](references/resource-lifecycle.md)、[契约和迁移](references/contracts-and-migrations.md)。按[验证规则](references/verification.md)选择最小证据。初始化只生成当前能力需要的产品快照，升级工作区不回写产品门禁。
