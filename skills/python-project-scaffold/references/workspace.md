# 本地工作区

仅在用户明确要求时维护。先检查目录、摘要、并行编辑和 Git 排除范围，备份项目定制内容和受影响原件。默认接入仅补 plan，不改根文件或 Git 策略。既有项目检查 pytest 收集范围，必要时显式指定 tests。无清单且与标准文件冲突时先人工合并。

## 安装与维护

在目标根设 `S="$HOME/.agents/skills/python-project-scaffold"`。从可信 Linux Python 3.11 至 3.13 环境运行。每个写操作先带 --dry-run 预览，确认 add、keep、update、move、protected、conflict、missing、版本和来源后去掉该参数。

- 首次接入用 `python3 -I -B "$S/scripts/init_workspace.py" --target "$PWD" --dry-run`。已有 0.2.0 先用备份的可信 0.3.0 生成器加 --upgrade。0.3.0 用可信 0.4.0 工具升级，0.4.0、0.5.0 或 0.5.1 可直接用 0.6.0 升级。先用旧版工具恢复中断。仅接受旧清单、标记和模板摘要一致的已知布局，保留所选能力。旧根 verification 下的两个文件受保护，按实际引用另审旧项目 README、CI 和自定义脚本。
- 0.3.0 及以上项目在根运行 `python3 -I -B plan/tools/workspace.py status` 或 check。前者给出本地状态、可用来源和修改，后者检查文件及导航并以退出码报告异常。离线查询无需共享 Skill。通用依赖检查用 `python3 -I -B plan/tools/inspect_project.py --target . --check`，仅适用于启用 dependency-check 的工作区。
- 本地入口写操作为 upgrade、repair 或 export --target /独立空目录。可加 --kit /可信的离线Skill目录。repair 只从摘要匹配的同版来源恢复清单中缺失的工具，保留定制。未安装入口时可直接用生成器加 --repair。禁止通过修改版本字段强行升级。
- 中断时先查看 plan/.workspace-migration.json 和本地清单。用相同已核验版本的生成器重新预览 --upgrade。先补齐受管快照，最后提交清单，提交后仅清退已确认的旧文件。来源不明或内容冲突时停下比对备份，保护并行更改。不要手动删除迁移标记。
- 用 --export 时只分发渲染的 plan，禁止复制已有仓库的项目历史、收据和个人授权。复制到新位置后执行 status、check 与 session.py list，确认无旧任务。
- 恢复历史为独立操作。私有 manifest.json 使用 project、source 和 files（相对路径到 SHA-256），清单摘要独立保存。仅恢复已审阅的 plan 项目内容、tests、verification，排除工具、版本与生成清单。用生成器额外指定 --backup /备份 --project 标识 --source 来源 --sha256 清单摘要，先隔离预览、试恢复，再向同项目补缺。已有同名内容不同则停止。

0.6.0 更新工具、模板、验证指南与测试。沿用已有 plan + session 或带 dependency-check 的能力集。保持根 Ruff 约束，不向项目投放覆盖 lint 规则的子配置。使用同版 alignment，保留原依赖策略。升级前校验来源，保存受管原件与清单，执行 upgrade --dry-run，确认只变更受管文件、清单和临时日志，若预览出现补建非受管文件则单独核对范围，再执行 upgrade 和 check。中断时使用同一目标版本重试，冲突时保留修改，禁止手改摘要。需要回退时在隔离副本恢复整套原受管文件和对应旧清单，验证无并行修改后再按授权恢复。未升级的项目仍可使用原本地工具。
