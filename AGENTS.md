# 规则仓库维护

- 只维护通用工程能力。先读 [README](README.md) 和对应 Skill。项目业务、真实计划、运行数据、凭据和项目专属验证器不入库。
- 用户级源码在 skills/，按项目选装的通用能力在 project-skills/。项目专属实现和配置留在各自项目。不要把用户安装副本回灌为源码。Plan 工具只改 engineering-workspace 内的空白模板，禁止复制某项目的完整 plan 或另建一套脚本。项目选装必须显式指定项目和名称，不得随用户安装、空仓或 Plan 初始化自动投放。
- 新增可安装 Skill 时审查依赖、触发范围及分发文件，显式修改安装清单、distribution.txt 和 .gitignore。engineering-workspace 与 python-project-engineering 同版发布，Go/Rust Skill 独立维护。工作区受管内容变更时提供版本迁移和回退验证。
- 安装器改动运行临时 HOME 测试。规则变更按影响选择 Skill 自测。保留原反例和断言，禁止使用真实业务数据。安装、项目接入、提交和推送分别按用户要求执行。
- 通用操作说明集中维护在 `docs/` 下三篇最小文档（[协作总手册](docs/engineering-workspace-rules.md)、[多语言指南](docs/language-guides.md)、[维护与迁移](docs/maintenance-and-migration.md)）。[中文](README.md)与[英文](README.en.md)首页同步命令、链接和安全边界。版本及具体策略以对应 Skill 为准。项目实例只保留接入说明和项目差异。

## 提交与分发前

- 仅收录通用说明、Skill、工程与空白工作区模板、安装和检查工具、最小示例及隔离测试。新增或移动文件时逐项审查后编辑 distribution.txt，使用排序且唯一的仓库相对路径。禁止从当前磁盘自动批准未知文件。
- 拒绝真实应用代码、专属验证器、会话及验收历史、模型、凭据和环境配置。不得靠忽略、换名或移到测试目录规避审查。订单实现只能是 python-project-engineering 的 tests/fixtures/orders 下的合成夹具。
- 提交前运行 `python3 -I -B -m unittest discover -s tests -v`，人工审阅 Git 实际差异、未跟踪和忽略的内容。静态特征无法证明业务语义或发现所有敏感信息。可疑项只报路径和原因，先本地核实再分发。先验证干净副本，再运行安装器。

入口变更先读[执行入口](skills/python-project-engineering/references/entrypoints.md)。按[手册](docs/engineering-workspace-rules.md)验证生成和存量审计，保护既有命令、部署与业务结果。涉及安装实际更新时完整解析 stdout，并单独校验 stderr 和回退原件。

1.0.0 变更以 engineering-workspace 的 references/ 下通用基线（架构、代码设计、数据库设计、资源、契约、验证、可观测性、安全）与各语言 Skill 规范为唯一来源。受管修改要验证已支持清单、两种能力集、根与局部格式、用户编辑、异常恢复及离线运行。按交付拆分任务。保留硬错误，未经授权不切换安装或升级项目。

发布迁移资产前按 engineering-workspace 的 references/workspace.md 核实上一发行系列和当前较早补丁。先保留可信的完整旧工具，再同步精确登记、分发清单与拒绝测试。模板改动须验证未点名计划的普通需求，规则更新不自动改写已接入项目。
