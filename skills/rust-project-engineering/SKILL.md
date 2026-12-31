---
name: rust-project-engineering
description: "用于 Rust 后端与 CLI 工程的空仓 Workspace 初始化（init）、存量架构只读审计（audit）与日常开发评审（develop），统一 Cargo Workspace 多 Crate 分层、DDD 领域边界、编译器级单向 DAG、合理化抽象、数据库所有权与 unsafe 隔离。普通文案或纯前端修改无需触发。"
license: MIT
---

# Rust 工程架构、初始化与质量门禁

先读目标仓库的 `AGENTS.md`、`Cargo.toml`、`rust-toolchain.toml`、`Makefile`/`justfile` 与现有架构说明，再按[架构与三语言同构规范](references/architecture.md)、[领域与代码设计](references/code-design.md)和[存储与数据库规范](references/storage-and-db.md)实施。跨语言基线（可观测性、安全、契约、验证与 Plan 工作区）复用同级 `engineering-workspace`。

## 三种工作模式（单 Skill 内建）

1. **`init`（空仓初始化）**：仅在空目录运行标准库脚本 `python3 -I -B <本Skill>/scripts/init_rust_workspace.py --target "$PWD" --name workspace-cli --prefix app --dry-run`，预览后去掉 `--dry-run` 生成根 `Cargo.toml`（含 `[workspace.metadata.engineering]` 与 `[workspace.lints]`）、6 个最小分层 Crate（`<prefix>-schemas`、`<prefix>-domain-core`、`<prefix>-workflow`、`<prefix>-db`、`<prefix>-api`、`<prefix>-cli`）、`rustfmt.toml`、`deny.toml`、`Makefile` 与 `AGENTS.md`。需要本地 Plan/Session 协作时，随后调用同级 `engineering-workspace/scripts/init_workspace.py --target "$PWD" --profile general --dry-run`（不复制 `plan/` 模板）。
2. **`audit`（存量只读审计）**：不修改源码，运行本 Skill 的离线架构门禁 `python3 -I -B <本Skill>/scripts/check_workspace_dag.py --root "$PWD"`，配合 `cargo metadata --no-deps` 盘点 Crate 依赖越界、领域运行时污染、数据库驱动多点泄漏、`unsafe` 越界与生产 `unwrap/expect/panic`。
3. **`develop`（日常开发与评审）**：遵循下方 5 条核心红线增量实施，改动后运行 `make verify`（含 `cargo fmt --all -- --check`、`cargo clippy`、`cargo test --workspace`、`cargo deny check` 与 `check_workspace_dag.py`）。

## 五条核心架构红线

1. **Cargo Workspace 编译器级单向 DAG**：按分层与业务域拆分为多 Crate（`*-cli`、`*-api`、`*-workflow`、`*-domain-*`、`*-native`、`*-db`、`*-schemas`），借 Cargo 原生禁止 Crate 循环依赖。
2. **入口收敛与同构 API**：唯一二进制入口在 `crates/<prefix>-cli/src/{main,cli,bootstrap,app}.rs`（`main.rs` 极薄、`bootstrap.rs` 独占装配、`app.rs` 独占生命周期）；`crates/<prefix>-api/src/` 保持与 Python/Go 同构的单数子模块 `router.rs`、`handler/`、`request/`、`response/`、`middleware/`。
3. **DDD 领域纯度与合理化抽象**：核心领域 `*-domain-*` 零 `tokio`/`axum`/`sqlx`/`rusqlite`/`reqwest` 依赖；优先用 `enum` 状态机 + Newtype + 自由函数，克制 `Trait`/`dyn` 防泛型地狱；仅在 `*-workflow` 定义消费者侧小 `trait` 由 `bootstrap.rs` 注入。
4. **错误分层、安全边界与并发红线**：库与领域统一用 `thiserror` 强类型错误，二进制入口可用 `anyhow`；生产代码全局 `#![forbid(unsafe_code)]` 且禁止 `.unwrap()`/`.expect()`/`panic!()`，仅 `*-native` 局部放开 `unsafe` 并写 `// SAFETY:` 契约；CPU 密集计算移交 `spawn_blocking`/`rayon`，严禁跨 `.await` 持有标准库锁。
5. **统一工具链与离线门禁**：配置模板见 [rustfmt.toml](assets/rustfmt.toml)、[workspace_lints.toml](assets/workspace_lints.toml)、[deny.toml](assets/deny.toml) 与 [Makefile.in](assets/Makefile.in)。

```bash
python3 -I -B "$HOME/.agents/skills/rust-project-engineering/scripts/check_workspace_dag.py" --root .
```
