---
name: rust-project-engineering
description: "用于 Rust 后端与工具工程的 Cargo Workspace 多 Crate 分层、DDD 领域边界、编译器级单向 DAG 门禁、合理化抽象与设计模式取舍、unsafe 边界隔离及 Clippy/rustfmt/cargo-deny 规范统一。普通文案或纯前端修改无需触发。"
license: MIT
---

# Rust 工程架构与质量门禁

先读目标仓库的 `AGENTS.md`、`Cargo.toml`、`rust-toolchain.toml`、`Makefile`/`justfile` 与现有架构说明，再按[架构与三语言同构规范](references/architecture.md)和[领域与代码设计](references/code-design.md)实施。

1. **Cargo Workspace 编译器级单向 DAG**：中大型工程按分层与业务域拆分为多 Crate（`app-cli`、`app-api`、`app-workflow`、`app-worker`、`app-domain-*`、`app-native`、`app-db`、`app-store`、`app-engine`、`app-config`、`app-schemas`），借 Cargo 原生禁止 Crate 循环依赖。
2. **入口收敛与同构 API**：唯一二进制入口在 `crates/app-cli/src/{main,cli,bootstrap,app}.rs`（`main.rs` 极薄、`bootstrap.rs` 独占装配、`app.rs` 独占生命周期）；`crates/app-api/src/` 保持与 Python/Go 同构的单数子模块 `router.rs`、`server.rs`、`handler/`、`request/`、`response/`、`middleware/`。
3. **DDD 领域纯度与合理化抽象**：核心领域 `app-domain-*` 零 `tokio`/`axum`/`sqlx`/`rusqlite`/`reqwest` 依赖；优先用 `enum` 状态机 + Newtype + 自由函数，克制 `Trait`/`dyn` 防泛型地狱；仅在 `app-workflow/src/ports.rs` 定义消费者侧小 `trait` 由 `bootstrap.rs` 注入。
4. **错误分层、安全边界与并发红线**：库与领域统一用 `thiserror` 强类型错误，二进制入口可用 `anyhow` 串联上下文；生产代码全局 `#![forbid(unsafe_code)]` 且禁止 `.unwrap()`/`.expect()`/`panic!()`，仅 `app-native` 局部放开 `unsafe` 并写 `// SAFETY:` 契约；CPU 密集计算移交 `spawn_blocking`/`rayon`，严禁跨 `.await` 持有标准库锁。
5. **统一工具链与静态架构门禁**：配置模板见 [rustfmt.toml](assets/rustfmt.toml)、[workspace_lints.toml](assets/workspace_lints.toml)、[deny.toml](assets/deny.toml)。提交前核对 `cargo fmt --all -- --check`、`cargo clippy --workspace --all-targets -- -D warnings`、`cargo test --workspace --locked`、`cargo deny check`，并运行内置离线架构门禁：

```bash
python3 -I -B .agents/skills/rust-project-engineering/scripts/check_workspace_dag.py --root .
```

接入通用 Plan/Session 工作区时在纯 `Cargo.toml` 仓库使用 `init_workspace.py --profile general`（默认自动识别），不引入 Python 专属检查器。
