# 本地工作区

仅在用户明确要求时维护。先检查目录、摘要、并行编辑和 Git 排除范围，备份项目定制内容和受影响原件。默认接入仅补 plan，不改根文件或 Git 策略。既有项目检查 pytest 收集范围，必要时显式指定 tests。无清单且与标准文件冲突时先人工合并。

## 安装与维护

在目标根设 `S="$HOME/.agents/skills/python-project-scaffold"`。从可信 Linux Python 3.11 至 3.13 环境运行。每个写操作先带 --dry-run 预览，确认 add、keep、update、move、protected、conflict、missing、版本和来源后去掉该参数。

- 首次接入用 `python3 -I -B "$S/scripts/init_workspace.py" --target "$PWD" --dry-run`（Go/Rust/前端/多语言仓库可加 `--profile general`，纯 `go.mod`/`Cargo.toml` 仓默认自动选用 `general` 省略 Python 依赖检查器）。当前直接支持 0.6.0 到 0.7.0。先用旧版工具恢复中断。仅接受旧清单、标记和模板摘要一致的已知布局，保留所选能力。旧根 verification 下的两个文件受保护，按实际引用另审旧项目 README、CI 和自定义脚本。
- 0.3.0 及以上项目在根运行 `python3 -I -B plan/tools/workspace.py status` 或 check。前者给出本地状态、可用来源和修改，后者检查文件及导航并以退出码报告异常。离线查询无需共享 Skill。通用依赖检查用 `python3 -I -B plan/tools/inspect_project.py --target . --check`，仅适用于启用 dependency-check 的工作区。
- 本地入口写操作为 upgrade、repair 或 export --target /独立空目录。可加 --kit /可信的离线Skill目录。repair 只从摘要匹配的同版来源恢复清单中缺失的工具，保留定制。未安装入口时可直接用生成器加 --repair。禁止通过修改版本字段强行升级。
- 中断时先查看 plan/.workspace-migration.json 和本地清单。用相同已核验版本的生成器重新预览 --upgrade。先补齐受管快照，最后提交清单，提交后仅清退已确认的旧文件。来源不明或内容冲突时停下比对备份，保护并行更改。不要手动删除迁移标记。
- 用 --export 时只分发渲染的 plan，禁止复制已有仓库的项目历史、收据和个人授权。复制到新位置后执行 status、check 与 session.py list，确认无旧任务。
- 恢复历史为独立操作。私有 manifest.json 使用 project、source 和 files（相对路径到 SHA-256），清单摘要独立保存。仅恢复已审阅的 plan 项目内容、tests、verification，排除工具、版本与生成清单。用生成器额外指定 --backup /备份 --project 标识 --source 来源 --sha256 清单摘要，先隔离预览、试恢复，再向同项目补缺。已有同名内容不同则停止。

0.7.0 合并了 `0.6.0` 之后的全部能力升级：修复 `__version__` 公开双下划线属性误判、受管脚本 88 列合规与解释器版本提示；新增 `logging`/`ai_pipeline`/`ai_model`/`sdk_entry` 角色与声明式单点/隔离门禁；增加 `.agents`/`.codex` 卫生自检与长任务阶段折叠规范；扩展多语言工作区接入（支持 `go.mod`/`package.json`/`Makefile` 与 `--profile general`）并新增 Go 与前端工程项目级 Skill。保持既有 `plan+session` 与 `dependency-check` 能力集升级路径不变。保持根 Ruff 约束，不向项目投放覆盖 lint 规则的子配置。使用同版 alignment，保留原依赖策略。升级前校验来源，保存受管原件与清单，执行 upgrade --dry-run，确认只变更受管文件、清单和临时日志，若预览出现补建非受管文件则单独核对范围，再执行 upgrade 和 check。中断时使用同一目标版本重试，冲突时保留修改，禁止手改摘要。需要回退时在隔离副本恢复整套原受管文件和对应旧清单，验证无并行修改后再按授权恢复。未升级的项目仍可使用原本地工具。

## 旧版支持窗口

来源按主、次版本划分系列。只接纳上一实际发行系列和本系列早于当前补丁的已登记版本。相同版本核对完整内容，拒绝未知补丁、降级与跳级。授权来源以 scripts/init_workspace.py 的 MIGRATIONS 精确版本和摘要为准。只在旧版升级时读对应 assets/migrations 文件。安装或分发时核对全部登记。单份损坏时从可信发行包恢复，不能修改项目清单。

0.4.0 已退出本次直升范围。需要桥接时从可信提交 699c2004abc6f42473dd19f8bd92c96e215d19e9 取完整旧工具，核实来源和摘要，在副本中显式指定旧工具 --kit 预演和升级，再用现版 check 及二次预演。两套工具都显示 0.6.0，不能只比版本。更早来源逐级核实工具和输入，缺少可信工具时停在对应步骤。

发布前冻结上一版完整工具和两种能力的空白导出，验证冲突与恢复再轮换精确登记和分发路径。若以后发布 0.6.1，保留已发布的 0.5 系列和 0.6.0。到 0.7.0 时只保留已发布的 0.6 系列。跨主版本按实际上一发行系列登记。不得按目录扫描结果、通配符或次版本减一授予升级权限。

发布评审先核对实际发行记录与两个 Skill 的 VERSION。tests/test_distribution.py 中的发行预期独立于运行时登记，只有评审新的发行组合时才一起更新。验证实际加载能接受全部获准来源，逐一比对登记、资产和 distribution.txt。同步漏掉同一版本也应阻断。验证分发与安装后再投放。
