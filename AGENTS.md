# 规则仓库维护

- 只维护通用工程能力。先读 [README](README.md) 和对应 Skill。项目业务、真实计划、运行数据、凭据和项目专属验证器不入库。
- 用户级源码在 skills/，按项目选装的通用能力在 project-skills/。项目专属实现和配置留在各自项目。不要把用户安装副本回灌为源码。Plan 工具只改 scaffold 内的空白模板，禁止复制某项目的完整 plan 或另建一套脚本。项目选装必须显式指定项目和名称，不得随用户安装、空仓或 Plan 初始化自动投放。
- 新增可安装 Skill 时审查依赖、触发范围及分发文件，显式修改安装清单、distribution.txt 和 .gitignore。scaffold 与 alignment 同版发布，数据库资产独立。工作区受管内容变更时提供版本迁移和回退验证。
- 安装器改动运行临时 HOME 测试。规则变更按影响选择 Skill 自测。保留原反例和断言，禁止使用真实业务数据。安装、项目接入、提交和推送分别按用户要求执行。
- 通用操作说明只维护在 [工程协作手册](docs/engineering-workspace-rules.md)。[中文](README.md)与[英文](README.en.md)首页同步命令、链接和安全边界。版本及具体策略以对应 Skill 为准。项目实例只保留接入说明和项目差异。

## 提交与分发前

- 仅收录通用说明、Skill、工程与空白工作区模板、安装和检查工具、最小示例及隔离测试。新增或移动文件时逐项审查后编辑 distribution.txt，使用排序且唯一的仓库相对路径。禁止从当前磁盘自动批准未知文件。
- 拒绝真实应用代码、专属验证器、会话及验收历史、模型、凭据和环境配置。不得靠忽略、换名或移到测试目录规避审查。订单实现只能是 scaffold 的 tests/fixtures/orders 下的合成夹具。
- 提交前运行 `python3 -I -B -m unittest discover -s tests -v`，人工审阅 Git 实际差异、未跟踪和忽略的内容。静态特征无法证明业务语义或发现所有敏感信息。可疑项只报路径和原因，先本地核实再分发。先验证干净副本，再运行安装器。

入口变更先读[执行入口](skills/python-project-scaffold/references/entrypoints.md)。按[手册](docs/engineering-workspace-rules.md)验证生成和存量审计，保护既有命令、部署与业务结果。涉及安装实际更新时完整解析 stdout，并单独校验 stderr 和回退原件。
