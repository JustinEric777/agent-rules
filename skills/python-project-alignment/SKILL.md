---
name: python-project-alignment
description: "明确要求将已有 Python 工程的架构、模块边界或代码风格对齐到统一规范时使用。支持只读 audit、迁移 plan、按授权分步 apply。局部修复无需启动迁移。"
---

# 存量项目逐链对齐

核对本 Skill 的 assets/VERSION 与相邻 python-project-scaffold 的 assets/VERSION 一致，读取其 references/architecture.md 与 references/engineering.md。缺少同版工具时仅给出人工盘点范围，暂停 apply。使用绝对路径指定目标和工具。先读目标规则、现有调用者与公开契约。未指定模式只做 audit，禁止用初始化器覆盖已有项目。

1. **audit**　运行 `python -I -B /本Skill/scripts/audit.py --target /项目` 进行静态盘点。核对输出、配置、CI、普通入口与持久化写入位置。只读源码，避免启动应用、导入目标模块或写入报告。输出路径、责任、建议位置、调用者、风险、必须调整或保留的差异表。标记动态依赖、未配置门禁和未验证契约。
2. **plan**　按目标、候选和完成条件查重，同一交付更新原页。首次整体对齐可用 plan/active/project-alignment.md，独立验收、授权或回退目标用 plan/active/<目标>.md，索引只登记一次。T1 局部修复直接处理。父页只保留依赖、引用、集成验收和关闭条件，子页维护独立进度。超过 500 行先评估，单一验收边界可保留。选择一条链，记录基线、迁移顺序、通过和停止条件、回退来源、授权和检查点。保留既有任务和并行改动。无需改源码。
3. **apply**　只对明确允许的链执行。先用隔离夹具记录 API 路径和错误、CLI 退出码及输出、数据保留、任务或构建入口等实际相关契约。备查受影响文件内容和摘要。按入口、协议、用例、领域与适配器逐层迁移。同步调用者、脚本、测试、文档与依赖表。公开契约未获授权不得破坏。按项目配置运行最小测试和风格检查，已有门禁优先。配置了 tool.engineering.allowed 时给盘点命令加 --check。对比成功、失败和实际数据。异常时停止该步，只恢复能确认是本轮修改的内容，保留并行变更。验收后再进入下一条链。

交付区分原样保留、已迁移、未验证和阻塞项。普通代码格式修复不触发全仓迁移。

同版 references/code-design.md 指导函数、实体、用例与适配器取舍。references/module-boundaries.md 决定归属，references/coding-style.md 决定风格。audit 将 roles、public、callers、possible_writes、manual_review、style 和 CI 线索与真实入口逐一比对。区分配置推断、实测和未知。先列旧版 allowed 缺失的模块与公开面，确认后再改配置。核对受信文件的 Ruff 有效设置和原诊断，新增文件全过，修改文件无新增问题。禁止放宽依赖、排除源码或重排全仓来消除报告。仅 audit 有脚本，plan 和 apply 是分步协作指令。第二条业务链逐项核实公开操作、原数据保留和唯一写入方。

审计时结合代码设计文档解释重复回调和原样转发提示。核对依赖生命周期、状态归属、职责集中、重复业务规则与契约保护。没有实际收益时保留简单函数或适配器。提示和类的数量不改变门禁结论。architecture_tests 仅表示检测到可能的测试文件和同源快照，执行前需确认项目测试框架和真实发现范围。已有等效门禁时优先复用。

先盘点源码根的 bootstrap.py 和 cli/cli.py。装配按单文件收敛。CLI 默认一个实现文件，先区分真正的辅助职责和纯转发。历史公开命令、导入、console script、冻结入口和部署脚本逐个核实调用者。布局偏差作为建议报告，不授权时保留原契约，不自动创建别名或第二个入口。涉及入口时先读相邻 scaffold 的 references/entrypoints.md。audit 的 entrypoints 给出源码行、参数、子命令、应用与路由候选。结合 scripts、imports、callers 和 possible_writes 追到用例及写入方。entry_write_overlap 仅提示多个入口出现同名写操作。只静态提取根目录与 scripts/ 下不超过 256 KiB 的普通 .sh 中简单启动行。动态注册、命令别名、框架别名、外部部署、鉴权和实际资源释放需人工核对，不执行被审代码。仅 --check 的硬错误阻断，建议交由评审。

plan 记录管理、远程客户端、本机业务、HTTP 和前台进程各自调用者、参数默认值、响应、双流、退出码、权限、托管方及回读。apply 每次只提取一条共享用例，保留原导入串、命令与项目标准库限制。验证一次请求一次写入和失败保留，异常只恢复本步。

## 分流和验证

按同版 `engineering-workspace` 的 `references/contracts-and-migrations.md`、`resource-lifecycle.md`、`verification.md`、`observability.md` 与 `security-baseline.md` 逐项对照。先辨别 CLI 是管理命令、进程 SDK 还是远程客户端，核对帮助、轻量查询与完整服务的依赖闭包。对持久化任务先查版本和历史引用。明确资源接纳点及提交后异常如何回读。

保留 errors、configured、退出状态和实际跳过范围。categories.error 是硬错误，unconfigured 需补齐真实映射，两者均不能放行。suggestion 需评审，runtime_unknown 需隔离补证。existing_debt 与 project_exception 初始为空，只在项目任务页记录有依据的存量债务和特例，附职责模块、有效范围、证据、复核条件和到期动作。禁止用特例抹除硬错误。

## 对齐任务维护规则

audit 阶段只读比对根 AGENTS.md、项目本地协作说明和同版 scaffold 的 assets/project/agents.md，逐项标明缺口。检查无建页提示时的主动判级、同目标复用、风险提级、暂停与答复前核对、显式续接、冲突和归档。对照实际差异与受影响的产品文档，标出已被替代的决定、证据适用范围及尚未通过的依赖。长任务先只读列出原章节、建议归属、依赖、验收、阻塞与回退。未经授权不搬移历史。项目独有的验证或授权要求单列。脚本只提供静态盘点，语义由 Agent 评审。

plan 阶段按交付边界组织，避免全项目任务承载所有日常需求。apply 仅在用户授权后增量合并根规则。先在合成任务验证实际建页与续接，再检查原任务及受管摘要。未经授权不初始化、升级或重写其他任务。
