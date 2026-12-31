# 工作区定向验收

在项目根用 python3 -I -B plan/tools/workspace.py check 核实本地快照。按改动选取 python -B -m pytest -q -p no:cacheprovider plan/tests/ 下的具体文件。产品选测显式指定 tests/。普通查询、预览不写收据。

有统一执行器的项目按其工作区范围运行。仅需要跨会话保留的行为记录到 reports/current/<场景>/result.json。同一场景覆盖旧结果，保留失败状态。work/managed 只放可确认归属的本轮临时数据。无执行器时记录实际命令、结果、证据范围和缺口即可。

通用项目可用 python3 -I -B plan/tools/inspect_project.py --target . 只读盘点。先确认源码范围、modules、public 及 allowed，再加 --check。项目若已有等效门禁，按变更择一执行。新仓优先使用同版 tests/architecture/inspect_project.py，升级协作工具不会重写产品快照。版本不同应评审差异，避免把空扫描或未配置当成通过。动态装配、归属和回滚用实际入口补证。

新建项目的默认产品测试含架构断言。相同候选已由默认测试覆盖时无需再跑独立脚本。只排查架构时用独立入口。测试发现要核实实际执行的断言和失败原因。设计建议保留人工评审，不能代替真实状态转换和回滚。

协作记录与产品专项分开：产品级回归、统一执行器与产品收据归根 `verification/`（或 `tests/`），工作区工具与协作收据归 `plan/verification/`。两者共用单场景覆盖契约（`reports/current/<场景>/result.json`）。记录候选、关键输入、环境、断言、退出、计数、证据和限制。保留原始状态。枚举、零收集、跳过、受阻和未执行均不算通过。复用须指向输入、环境和断言相同的原始实测。失败替换旧成功，未结束的进程和临时区先查归属。持久证据不要只指向临时路径。
