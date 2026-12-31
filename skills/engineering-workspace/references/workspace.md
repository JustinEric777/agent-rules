# 本地工作区

仅在用户明确要求时维护。先检查目录、摘要、并行编辑和 Git 排除范围，备份项目定制内容和受影响原件。默认接入仅补 `plan/`，不改根文件或 Git 策略。既有 Python 项目检查 pytest 收集范围，必要时显式指定 `tests`。无清单且与标准文件冲突时先人工合并。

## 安装与维护

在目标根设 `W="$HOME/.agents/skills/engineering-workspace"`。从可信 Linux Python 3.11 至 3.13 环境运行。每个写操作先带 `--dry-run` 预览，确认 `add`、`keep`、`update`、`move`、`protected`、`conflict`、`missing`、版本和来源后去掉该参数。

- 首次接入用 `python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run`（Go/Rust/前端/多语言仓库可加 `--profile general`，纯 `go.mod`/`Cargo.toml` 仓默认自动选用 `general` 省略 Python 依赖检查器）。当前 `1.0.0` 直接支持从已登记的上一发行系列 `0.7.0` 单跳升级。先用旧版工具恢复中断。仅接受旧清单、标记和模板摘要一致的已知布局，保留所选能力。
- 已接入 `1.0.0` 的项目在根运行 `python3 -I -B plan/tools/workspace.py status` 或 `check`。前者给出本地状态、可用来源和修改，后者检查文件及导航并以退出码报告异常。离线查询无需共享 Skill。Python 通用依赖检查用 `python3 -I -B plan/tools/inspect_project.py --target . --check`，仅适用于启用 `dependency-check` 的工作区。
- 本地入口写操作为 `upgrade`、`repair` 或 `export --target /独立空目录`。可加 `--kit /可信的离线Skill目录`。`repair` 只从摘要匹配的同版来源恢复清单中缺失的工具，保留定制。未安装入口时可直接用生成器加 `--repair`。禁止通过修改版本字段强行升级。
- 中断时先查看 `plan/.workspace-migration.json` 和本地清单。用相同已核验版本的生成器重新预览 `--upgrade`。先补齐受管快照，最后提交清单，提交后仅清退已确认的旧文件。来源不明或内容冲突时停下比对备份，保护并行更改。不要手动删除迁移标记。
- 用 `--export` 时只分发渲染的 `plan/`，禁止复制已有仓库的项目历史、收据和个人授权。复制到新位置后执行 `status`、`check` 与 `session.py list`，确认无旧任务。
- 恢复历史为独立操作。私有 `manifest.json` 使用 `project`、`source` 和 `files`（相对路径到 SHA-256），清单摘要独立保存。仅恢复已审阅的 `plan` 项目内容、`tests`、`verification`，排除工具、版本与生成清单。用生成器额外指定 `--backup /备份 --project 标识 --source 来源 --sha256 清单摘要`，先隔离预览、试恢复，再向同项目补缺。已有同名内容不同则停止。

## 1.0.0 对称架构与单跳升级说明

`1.0.0` 将跨语言工作区宿主与通用工程基线（分层、DDD 代码设计、数据库设计、契约、资源、可观测性、安全、验证）正式收敛到独立用户级 Skill **`engineering-workspace`**，将 Python 三件套合并为对称的 **`python-project-engineering`**，并将 Go/Rust 升格为用户级单 Skill、`pyinstaller-packaging` 下沉为项目选装。

- **旧 `0.7.0` 项目单跳升级**：`0.7.0` 项目的旧 `plan/tools/workspace.py` 校验 `SKILL = "python-project-scaffold"`，因此从 `0.7.0` 升级至 `1.0.0` 时在目标项目根直接运行：
  ```bash
  W="$HOME/.agents/skills/engineering-workspace"
  python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --upgrade --dry-run
  python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --upgrade
  python3 -I -B plan/tools/workspace.py check
  ```
  升级完成后，项目内的新 `plan/tools/workspace.py` 与 `plan/workspace.json` 自动切换指向 `engineering-workspace`，后续维护直接使用 `plan/tools/workspace.py` 即可。
- **回退原则**：升级前按项目备份 `plan/workspace.json` 与全部受管原件，在独立副本验证 `--upgrade --dry-run`、`--upgrade`、`check` 与二次预演。需要回退时在隔离副本恢复整套 `0.7.0` 受管文件与旧清单，确认无并行修改后再按授权恢复。未升级的项目仍可继续使用原本地工具。

## 旧版支持窗口

来源按主、次版本划分系列。只接纳上一实际发行系列和本系列早于当前补丁的已登记版本。相同版本核对完整内容，拒绝未知补丁、降级与跳级。授权来源以 `scripts/init_workspace.py` 的 `MIGRATIONS` 精确版本和摘要为准。只在旧版升级时读对应 `assets/migrations` 文件。安装或分发时核对全部登记。单份损坏时从可信发行包恢复，不能修改项目清单。

`0.6.0` 及更早版本已退出 `1.0.0` 直升窗口：需先用可信 `0.7.0` 工具完成至 `0.7.0` 的桥接升级与校验，再升级至 `1.0.0`。发布前冻结上一版完整工具和两种能力的空白导出，验证冲突、中断恢复与回退后再轮换精确登记与分发路径。

发布评审先核对实际发行记录与双方同步版本（`engineering-workspace` 与 `python-project-engineering` 的 `assets/VERSION`）。`tests/test_distribution.py` 中的发行预期独立于运行时登记，只有评审新的发行组合时才一起更新。验证实际加载能接受全部获准来源，逐一比对登记、资产和 `distribution.txt`。同步漏掉同一版本也应阻断。验证分发与安装后再投放。
