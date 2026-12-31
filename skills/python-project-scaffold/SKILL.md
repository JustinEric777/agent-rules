---
name: python-project-scaffold
description: "新建 Python 空仓或首次建立 Python 工程骨架时使用。跨语言 Plan/Session 工作区维护交给同级 engineering-workspace，存量业务结构调整交给 python-project-alignment。普通修复不初始化。"
---

# Python 工程骨架与边界规范

从本 Skill 根读取 [版本](assets/VERSION)、[分层规则](references/architecture.md)、[代码设计](references/code-design.md)和[实现清单](references/engineering.md)。跨语言 Plan/Session 工作区维护与通用工程基线位于同级 [engineering-workspace](../engineering-workspace/SKILL.md)。调用工具采用本 Skill 的绝对路径。生成器使用 Python 3.11 至 3.13，验证基线为 Linux Python 3.12。先读目标规则并确认目标、最低 Python、布局、首条业务链、数据归属和允许写入范围。

## 新项目先确认 Codex 模型

仅在用户要求实际初始化全新 Python 项目时，确认目标为空仓后，先用一次提问确认项目默认模型和推理强度（COT 级别）。可与其他必要问题一起问。建议提示如下。

> 这个新项目的 Codex 默认模型和推理强度怎么设？
> 1. 使用 GPT-6.3 Astra + high，写入本项目配置（推荐）。
> 2. 沿用用户配置，不写项目模型设置。
> 3. 自定义模型和推理强度，写入本项目配置。

- 按本机可用模型和强度给出建议。无法核实时标明待核实，不自行降级。用户已为本项目明确选定的内容不重复询问，只补缺项。不得从其他项目或全局默认推断已确认。未答复时只做只读核对和预演，等确认再首次写入。
- 选择项目设置时，先说明将使用的值。空仓骨架成功生成后再创建本地 `.codex/config.toml`，默认模型与审查模型分别用 `model`、`review_model`，常规与规划强度分别用 `model_reasoning_effort`、`plan_mode_reasoning_effort`。除另有指定，两组各自取相同值，推荐组合对应 `gpt-6.3-astra` 和 `high`。只写确认的设置，解析 TOML 回读并核对忽略范围。若有既存配置、链接或并行变化，先报告差异，禁止覆盖。不要修改用户配置、信任、权限或 Hook，不承诺切换当前会话。
- 仅分析、仅预演、仅接入或维护工作区、存量对齐、重复执行和日常开发不触发。直接运行脚本保持非交互。

## 初始化与验收

1. **新建**　仅空仓使用 `python -B scripts/init_project.py --target /项目 --name orders --python 3.12 --layout root --features cli,workflow`。先读[执行入口](references/entrypoints.md)。CLI 只以 cli/cli.py 为入口，优先在文件内组织函数。需要具体依赖装配时只用源码根的 bootstrap.py。可选 src 布局、sqlite 或 postgresql。纯 HTTP 用 workflow,api 或 workflow,fastapi，双入口追加 cli，仅 FastAPI 需要前台进程才追加 server。数据库样例从相邻 python-db-engineering/assets 读取。每个写入步骤先用 --dry-run，比对 add、keep、update、conflict、missing 后用相同参数执行。
2. **工作区**　新项目生成后或已有仓库仅接入本地协作时，交由同级 [engineering-workspace](../engineering-workspace/SKILL.md) 执行 `python3 -I -B ../engineering-workspace/scripts/init_workspace.py --target /项目`（本 Skill 下的 `scripts/init_workspace.py` 仅保留面向 `0.7.0` 旧项目升级的薄转发桩）。默认只补 `plan/`，当前 `0.8.0` 仅接受已登记的 `0.7.0` 直升，详见[版本与恢复](../engineering-workspace/references/workspace.md)。已有本地维护入口时用 `plan/tools/workspace.py` 查看和维护。
3. **实现**　替换标签示例与测试，只创建本次业务所需模块。在 README 和架构说明写明普通入口与实际职责，按[归属判断](references/module-boundaries.md)与[代码风格](references/coding-style.md)更新 modules、public 和 allowed。三轮合成业务由 tests/order_sample.py 读取 tests/fixtures/orders，仅在隔离测试使用。夹具随 Skill 安装，禁止复制进普通项目。遇到已有业务需要迁移时先审查。
4. **验收**　按目标项目复现成功、典型失败、保存与回滚，默认产品测试已执行架构门禁，避免重复调用。核对 Ruff、依赖及产品测试与 plan/tests 的分离。交付实测命令、证据、未覆盖范围。生成项目运行时不应依赖个人工具目录。

自测入口在 tests 下。按需运行 `python -B tests/check.py scaffold`、`python -B tests/boundaries.py`、`python -B tests/order_sample.py`（同库三轮迭代）与 `python -B tests/skills.py`；工作区专项测试位于同级 `../engineering-workspace/tests/`。完整自测需要相邻 `engineering-workspace` 与数据库 Skill，及含 uv、setuptools、wheel、pytest、Ruff、FastAPI、httpx 和 Uvicorn 的开发环境。

涉及共享资源、公开接口或遗留数据时分别核对同级 `engineering-workspace` 的[生命周期](../engineering-workspace/references/resource-lifecycle.md)、[契约和迁移](../engineering-workspace/references/contracts-and-migrations.md)、[定向验证](../engineering-workspace/references/verification.md)、[可观测性](../engineering-workspace/references/observability.md)与[安全基线](../engineering-workspace/references/security-baseline.md)。初始化只生成当前能力需要的产品快照，升级工作区不回写产品门禁。

新项目从根 AGENTS.md 获得默认任务维护规则。按交付目标主动判级。模板验收用未点名 Skill 或计划的普通需求，覆盖补充、失败保留、暂停续接、独立交付拆分和文档回读，见[实现清单](references/engineering.md)。仅接入工作区不覆盖根规则，已有项目规则差异交由 alignment 审查。
