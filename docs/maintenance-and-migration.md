# 工作区维护、1.0.0 迁移与规则仓发布

[中文首页](../README.md) · [English](../README.en.md) · [协作总手册](engineering-workspace-rules.md) · [多语言实战指南](language-guides.md) · **维护与 1.0.0 迁移（本文）**

本手册覆盖本地 Plan 工作区接入与升级、离线导出与备份恢复、`0.7.0 → 1.0.0` 升级与旧目录清理，以及规则仓库本身的维护验收。详细协议与恢复边界见 [本地工作区规范](../skills/engineering-workspace/references/workspace.md)。

---

## 仅接入本地工程协作

在已有 `README.md`、`AGENTS.md`、`pyproject.toml`、`go.mod`、`Cargo.toml`、`package.json` 或 `Makefile` 的项目根目录仅补 `plan/`（保留原业务代码、依赖、根配置与 Git 策略）：

```text
用 $engineering-workspace 仅补当前仓 Plan 工作区，先预览冲突，保留 AGENTS.md、Git 策略、原计划、业务代码与测试。
```

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --dry-run
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD"
python3 -I -B plan/tools/check.py
```

- Go/Rust/前端/多语言项目可加 `--profile general` 仅安装 `plan` 与 `session`（纯 `go.mod`/`Cargo.toml` 仓默认自动选用 `general`）。
- 启用 `dependency-check` 的 Python 项目先跑 `python3 -I -B plan/tools/inspect_project.py --target .` 盘点（若系统 `python3` 低于项目 `requires-python`，改用 `.venv/bin/python`），配置完整后再加 `--check`。

## 同步最新规则到已有项目

先在规则仓根目录执行 `python3 -I -B install.py --dry-run` 预览并更新用户级 Skill，再在目标项目根目录新开会话：

```text
用 $engineering-workspace 预览升级受管工作区并增量同步 AGENTS.md 通用规则，保留业务源码、入口与历史。
```

- 先核对 `status`、`check` 与 `upgrade --dry-run`；若受管文件全部 `keep` 则跳过写入。升级受管工作区与迁移业务源码是两个独立动作，不重跑空仓生成器。

## 本地维护、离线导出与换机恢复

### 本地日常维护命令

```bash
python3 -I -B plan/tools/workspace.py status
python3 -I -B plan/tools/workspace.py check
python3 -I -B plan/tools/workspace.py upgrade --dry-run
python3 -I -B plan/tools/workspace.py repair --dry-run
python3 -I -B plan/tools/workspace.py export --target /独立空目录 --dry-run
```

- `status` 与 `check` 离线运行，无需联网或共享 Skill。`repair` 只补同版缺失工具，保留用户手改文件。`export` 只导出空白 `plan/`。禁止手改版本号或删除 `plan/.workspace-migration.json`。

### 新克隆、换机器与私有备份恢复

1. 在新机器克隆或复制已审阅的规则仓库，先 `--dry-run` 再运行 `python3 -I -B install.py`，新开会话确认 6 项用户级 Skill 发现正常。
2. 离线分发空白工作区：`python3 -I -B "$HOME/.agents/skills/engineering-workspace/scripts/init_workspace.py" --target /空目录 --export --dry-run`，确认后去掉预览参数，仅复制 `plan/` 至无冲突目标根。
3. 恢复同项目私有历史需准备经审阅的 `manifest.json`（含 `project`、`source` 与 `files` 相对路径到 SHA-256 映射，排除工具、受管模板与生成清单），先隔离预览与试恢复：

```bash
W="$HOME/.agents/skills/engineering-workspace"
python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --backup /已审阅备份 --project 项目标识 --source 来源 --sha256 清单摘要 --dry-run
```

### 目录职责与复制边界

| 路径 | 职责与复制边界 |
|---|---|
| `plan/tools/`、`plan/tests/` | Session 只读查询、计划检查及其测试，从同版模板生成 |
| `plan/templates/`、`plan/docs/` | 空任务/能力/归档模板及项目本地协作说明 |
| `plan/active/`、`plan/areas/`、`plan/archive/` | 各项目私有任务与历史，**禁止**跨项目复制或回灌规则仓 |
| `engineering-workspace/assets/workspace/` | 全仓唯一空白工作区模板来源 |
| `tests/` | 项目产品测试，与 `plan/tests/` 分离发现与执行 |

---

## 1.0.0 使用与迁移

1. **升级窗口（`0.7.0 → 1.0.0` 单跳直升）**：
   - 本次将跨语言底座收敛至 `engineering-workspace`（`1.0.0`），合并 Python 三件套为 `python-project-engineering`（`1.0.0`），Go/Rust 升格为用户级、`pyinstaller-packaging` 下沉为项目选装。
   - **开发机用户级安装升级**：在规则仓根先 `--dry-run` 再运行 `python3 -I -B install.py`。安装器自动兼容旧 `0.7.0` 的 `~/.agents/.agent-rules.json`，将未改动的已合并或下沉旧目录（`python-project-scaffold`、`python-project-alignment`、`python-db-engineering`、`pyinstaller-packaging`）与旧记录一并移入 `~/.agents/.agent-rules-*/previous/` 备份，并从 `~/.agents/skills/` 自动移除（`remove`）；若旧目录存在本地修改或未登记内容则报 `conflict` 停止，不误删自定义文件。
   - **既有 `0.7.0` 项目工作区单跳升级**：备份 `plan/workspace.json` 与全部受管原件，在独立副本预演确认后于目标项目根运行：
     ```bash
     W="$HOME/.agents/skills/engineering-workspace"
     python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --upgrade --dry-run
     python3 -I -B "$W/scripts/init_workspace.py" --target "$PWD" --upgrade
     python3 -I -B plan/tools/workspace.py check
     ```
     升级后项目内的新 `plan/tools/workspace.py` 自动指向 `engineering-workspace`。`0.6.0` 及更早版本先用可信 `0.7.0` 工具桥接至 `0.7.0`。
   - **旧 Go/Rust 项目去遮蔽**：此前通过 `--project` 安装过 `go-project-engineering` 或 `rust-project-engineering` 的仓库，升级用户级 Skill 后移除项目 `.agents/skills/` 内旧副本以避免遮蔽；`install.py` 对旧项目 `.agents/.agent-rules.json` 保持兼容并在 stderr 提醒。
2. **回退原则**：需要回退时，先在隔离副本恢复整套 `0.7.0` 受管文件与旧 `plan/workspace.json`，确认无并行编辑且 `workspace.py check` 通过后再按授权恢复。

---

## 规则仓库维护与发布前核对

### 谁负责维护

| 变更对象 | 修改位置 | 生效方式 |
|---|---|---|
| 跨语言基线与 Plan 模板 | `skills/engineering-workspace/` | 仓内验证 + 版本/迁移/回退验收 → 安装器更新 → 逐项目预览升级 |
| 主力语言 Skill | `skills/{python,go,rust}-project-engineering/` | 仓内专项测试 → 安装器更新 |
| 通用编码 / 文档 Skill | `skills/{karpathy-guidelines,project-doc-creator}/` | 仓内测试 → 安装器更新 |
| 项目选装专项 | `project-skills/` | 仓内测试 → 目标项目显式 `--project --skill` 更新 |
| 业务源码、真实任务与收据 | 各业务项目仓库 | 本地维护，严禁回灌规则仓 |

### 发布前四项核对

1. **分发清单与磁盘**：新增或移动文件逐项审查后更新排序唯一的 [distribution.txt](../distribution.txt) 与 [.gitignore](../.gitignore)，排除业务源码、真实计划、模型、凭据与环境配置。
2. **Git 与双语一致性**：核对 `git status` / `git diff`，确认 `README.md` 与 `README.en.md` 的所有 `bash` 块逐字节一致、全部相对链接与锚点有效。
3. **临时 HOME 安装验证**：使用干净副本与临时 HOME 校验添加、幂等、更新、冲突、互斥、故障回退与退役目录自动清理及备份。
4. **专项与迁移验收**：按影响在规则仓库根目录执行以下验证（维护约定见 [AGENTS.md](../AGENTS.md)）：

```bash
python3 -I -B -m unittest discover -s tests -v
python3 -B skills/engineering-workspace/tests/check.py workspace
python3 -B skills/python-project-engineering/tests/check.py scaffold
python3 -B skills/python-project-engineering/tests/boundaries.py
python3 -B skills/python-project-engineering/tests/order_sample.py
python3 -B skills/python-project-engineering/tests/alignment.py
python3 -B skills/python-project-engineering/tests/skills.py
python3 -B -m pytest -q -p no:cacheprovider skills/python-project-engineering/tests/test_validate_db_module.py
```
