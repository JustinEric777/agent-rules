---
name: rust-project-engineering
description: "Rust Cargo Workspace 空仓 init、只读 audit、Crate DAG 门禁、unsafe 隔离与存储适配时使用。纯文案或纯前端修改不触发。"
license: MIT
---

# Rust 工程架构、初始化与质量门禁

先读目标仓 `AGENTS.md`、`Cargo.toml`、`rust-toolchain.toml` 与 `Makefile`。**按本次任务按需读取参考文档，不一次性全读：**

| 本次任务 | 仅需读取 |
|---|---|
| `init`（空仓 Workspace） | 直接预览运行 `scripts/init_rust_workspace.py`；按需查 [rustfmt.toml](assets/rustfmt.toml) / [workspace_lints.toml](assets/workspace_lints.toml) / [deny.toml](assets/deny.toml) / [Makefile.in](assets/Makefile.in) |
| `audit` / Crate 分层与 DAG | [架构与同构规范](references/architecture.md) + 运行 `scripts/check_workspace_dag.py` |
| DDD、Trait/Enum 与并发评审 | [Rust 代码设计](references/code-design.md)（通用决策树见同级 `engineering-workspace`） |
| 数据库驱动、事务与迁移 | [Rust 存储适配](references/storage-and-db.md)（通用原则见同级 `engineering-workspace`） |

## 三模式与核心红线

1. **`init`（空仓）**：`python3 -I -B <本Skill>/scripts/init_rust_workspace.py --target "$PWD" --name workspace-cli --prefix app --dry-run`，核对后去掉 `--dry-run`（生成 6-Crate Workspace、`rust-toolchain.toml`、`rustfmt.toml`、`deny.toml`、`Makefile` 与 `AGENTS.md`）。需要 Plan 工作区时调用同级 `engineering-workspace/scripts/init_workspace.py --target "$PWD" --profile general --dry-run`。
2. **`audit`（存量只读）**：不改源码，运行离线门禁并配合 `cargo metadata --no-deps` 盘点依赖越界、领域运行时污染、DB 驱动泄漏、`unsafe` 与生产 `unwrap`：
   ```bash
   python3 -I -B "$HOME/.agents/skills/rust-project-engineering/scripts/check_workspace_dag.py" --root .
   ```
3. **Workspace DAG 与入口收敛**：多 Crate 借编译器禁环；唯一二进制入口在 `crates/<prefix>-cli/src/{main,cli,bootstrap,app}.rs`；`*-api` 保持单数子模块 `router`/`handler`/`request`/`response`/`middleware`。
4. **领域纯度与合理化抽象**：`*-domain-*` 零 `tokio`/`axum`/`sqlx`/`rusqlite`/`reqwest`；优先 `enum` 状态机 + Newtype + 自由函数，仅在 `*-workflow` 消费者侧定义小 `trait`。
5. **错误、`unsafe` 与并发红线**：库用 `thiserror`、入口可用 `anyhow`；全局 `#![forbid(unsafe_code)]` 且生产禁 `.unwrap()`/`.expect()`/`panic!()`，仅 `*-native` 局部放开 `unsafe` 并写 `// SAFETY:`；CPU 密集任务移交 `spawn_blocking`/`rayon`，禁跨 `.await` 持锁；交付前跑 `make verify`。
