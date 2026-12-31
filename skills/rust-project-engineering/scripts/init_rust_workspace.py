"""Initialize a minimal Cargo Workspace aligned with rust-project-engineering."""

import argparse
import json
import os
import re
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def safe(path):
    if ".." in path.parts or path.absolute() != path.resolve():
        raise ValueError(f"unsafe path: {path}")
    return path.absolute()


def build_files(name, prefix, edition):
    lints = (BASE / "assets/workspace_lints.toml").read_text(encoding="utf-8")
    rustfmt = (BASE / "assets/rustfmt.toml").read_text(encoding="utf-8")
    deny = (BASE / "assets/deny.toml").read_text(encoding="utf-8")
    makefile = (BASE / "assets/Makefile.in").read_text(encoding="utf-8")

    c_schemas = f"{prefix}-schemas"
    c_domain = f"{prefix}-domain-core"
    c_workflow = f"{prefix}-workflow"
    c_db = f"{prefix}-db"
    c_api = f"{prefix}-api"
    c_cli = f"{prefix}-cli"
    mod_schemas = c_schemas.replace("-", "_")
    mod_domain = c_domain.replace("-", "_")
    mod_workflow = c_workflow.replace("-", "_")
    mod_db = c_db.replace("-", "_")
    mod_api = c_api.replace("-", "_")

    root_toml = (
        "[workspace]\n"
        'resolver = "2"\n'
        'members = ["crates/*"]\n\n'
        "[workspace.package]\n"
        f'edition = "{edition}"\n'
        'version = "0.1.0"\n'
        'license = "MIT"\n\n'
        f"{lints.strip()}\n\n"
        "[workspace.metadata.engineering]\n"
        f'domain_crates = ["{c_domain}"]\n'
        'domain_forbidden_deps = ["axum", "tokio", "rusqlite", "sqlx", "reqwest"]\n'
        "unsafe_allowed_crates = []\n"
        "forbid_panics_in_prod = true\n\n"
        "[workspace.metadata.engineering.single_owner_deps]\n"
        f'rusqlite = ["{c_db}"]\n'
        f'sqlx = ["{c_db}"]\n\n'
        "[workspace.metadata.engineering.allowed]\n"
        f'{c_cli} = ["{c_api}", "{c_db}", "{c_workflow}", "{c_schemas}"]\n'
        f'{c_api} = ["{c_schemas}", "{c_workflow}"]\n'
        f'{c_workflow} = ["{c_domain}", "{c_schemas}"]\n'
        f'{c_domain} = ["{c_schemas}"]\n'
        f'{c_db} = ["{c_domain}", "{c_schemas}"]\n'
        f"{c_schemas} = []\n"
    )

    def crate_toml(crate_name, deps, is_bin=False):
        dep_lines = "".join(f'{d} = {{ path = "../{d}" }}\n' for d in deps)
        bin_block = (
            f'\n[[bin]]\nname = "{name}"\npath = "src/main.rs"\n' if is_bin else ""
        )
        return (
            "[package]\n"
            f'name = "{crate_name}"\n'
            "version.workspace = true\n"
            "edition.workspace = true\n"
            "license.workspace = true\n"
            f"{bin_block}\n"
            "[dependencies]\n"
            f"{dep_lines}\n"
            "[lints]\n"
            "workspace = true\n"
        )

    files = {
        "Cargo.toml": root_toml,
        "rust-toolchain.toml": (
            '[toolchain]\nchannel = "stable"\ncomponents = ["rustfmt", "clippy"]\n'
        ),
        ".gitignore": "/target/\n/plan/\n/.agents/\n/.codex/\n",
        "rustfmt.toml": rustfmt,
        "deny.toml": deny,
        "Makefile": makefile,
        f"crates/{c_schemas}/Cargo.toml": crate_toml(c_schemas, []),
        f"crates/{c_schemas}/src/lib.rs": (
            "/// Stable cross-layer DTO.\n"
            "#[derive(Debug, Clone, PartialEq, Eq)]\n"
            "pub struct LabelDto {\n"
            "    pub label: String,\n"
            "}\n"
        ),
        f"crates/{c_domain}/Cargo.toml": crate_toml(c_domain, [c_schemas]),
        f"crates/{c_domain}/src/lib.rs": (
            f"use {mod_schemas}::LabelDto;\n\n"
            "#[derive(Debug, Clone, PartialEq, Eq)]\n"
            "pub enum DomainError {\n"
            "    EmptyLabel,\n"
            "}\n\n"
            "#[derive(Debug, Clone, PartialEq, Eq)]\n"
            "pub struct Label(String);\n\n"
            "impl Label {\n"
            "    pub fn parse(raw: &str) -> Result<Self, DomainError> {\n"
            "        let trimmed = raw.trim();\n"
            "        if trimmed.is_empty() {\n"
            "            return Err(DomainError::EmptyLabel);\n"
            "        }\n"
            "        Ok(Self(trimmed.to_owned()))\n"
            "    }\n\n"
            "    pub fn to_dto(&self) -> LabelDto {\n"
            "        LabelDto { label: self.0.clone() }\n"
            "    }\n"
            "}\n\n"
            "#[cfg(test)]\n"
            "mod tests {\n"
            "    use super::*;\n\n"
            "    #[test]\n"
            "    fn rejects_blank_label() {\n"
            '        assert_eq!(Label::parse("   "), Err(DomainError::EmptyLabel));\n'
            "    }\n"
            "}\n"
        ),
        f"crates/{c_workflow}/Cargo.toml": crate_toml(
            c_workflow, [c_domain, c_schemas]
        ),
        f"crates/{c_workflow}/src/lib.rs": (
            f"use {mod_domain}::{{DomainError, Label}};\n"
            f"use {mod_schemas}::LabelDto;\n\n"
            "/// Consumer-side persistence port implemented by the db crate.\n"
            "pub trait LabelStore {\n"
            "    fn save(&self, label: &Label) -> Result<(), String>;\n"
            "}\n\n"
            "pub fn normalize_label<S: LabelStore>(\n"
            "    store: &S,\n"
            "    raw: &str,\n"
            ") -> Result<LabelDto, DomainError> {\n"
            "    let label = Label::parse(raw)?;\n"
            "    let _ = store.save(&label);\n"
            "    Ok(label.to_dto())\n"
            "}\n"
        ),
        f"crates/{c_db}/Cargo.toml": crate_toml(c_db, [c_domain, c_schemas]),
        f"crates/{c_db}/src/lib.rs": (
            f"use {mod_domain}::Label;\n\n"
            "/// Minimal persistence adapter; DB drivers belong only in this crate.\n"
            "#[derive(Debug, Default)]\n"
            "pub struct MemoryStore;\n\n"
            "impl MemoryStore {\n"
            "    pub fn record(&self, _label: &Label) -> Result<(), String> {\n"
            "        Ok(())\n"
            "    }\n"
            "}\n"
        ),
        f"crates/{c_api}/Cargo.toml": crate_toml(c_api, [c_schemas, c_workflow]),
        f"crates/{c_api}/src/lib.rs": (
            "pub mod handler;\n"
            "pub mod middleware;\n"
            "pub mod request;\n"
            "pub mod response;\n"
            "pub mod router;\n"
        ),
        f"crates/{c_api}/src/request.rs": (
            "#[derive(Debug, Clone)]\n"
            "pub struct LabelRequest {\n"
            "    pub label: String,\n"
            "}\n"
        ),
        f"crates/{c_api}/src/response.rs": (
            f"use {mod_schemas}::LabelDto;\n\n"
            "#[derive(Debug, Clone)]\n"
            "pub struct LabelResponse {\n"
            "    pub data: LabelDto,\n"
            "}\n"
        ),
        f"crates/{c_api}/src/middleware.rs": (
            'pub const REQUEST_ID_HEADER: &str = "x-request-id";\n'
        ),
        f"crates/{c_api}/src/handler.rs": (
            f"use {mod_workflow}::{{LabelStore, normalize_label}};\n\n"
            "use crate::request::LabelRequest;\n"
            "use crate::response::LabelResponse;\n\n"
            "pub fn handle_label<S: LabelStore>(\n"
            "    store: &S,\n"
            "    req: &LabelRequest,\n"
            ") -> Result<LabelResponse, String> {\n"
            "    let dto = normalize_label(store, &req.label)\n"
            '        .map_err(|_| "empty label".to_owned())?;\n'
            "    Ok(LabelResponse { data: dto })\n"
            "}\n"
        ),
        f"crates/{c_api}/src/router.rs": (
            f"use {mod_workflow}::LabelStore;\n\n"
            "use crate::handler::handle_label;\n"
            "use crate::request::LabelRequest;\n"
            "use crate::response::LabelResponse;\n\n"
            "pub fn dispatch_label<S: LabelStore>(\n"
            "    store: &S,\n"
            "    req: &LabelRequest,\n"
            ") -> Result<LabelResponse, String> {\n"
            "    handle_label(store, req)\n"
            "}\n"
        ),
        f"crates/{c_cli}/Cargo.toml": crate_toml(
            c_cli, [c_api, c_db, c_workflow, c_schemas], is_bin=True
        ),
        f"crates/{c_cli}/src/main.rs": (
            "mod app;\n"
            "mod bootstrap;\n"
            "mod cli;\n\n"
            "fn main() -> std::process::ExitCode {\n"
            "    cli::run(std::env::args().skip(1))\n"
            "}\n"
        ),
        f"crates/{c_cli}/src/cli.rs": (
            "use std::process::ExitCode;\n\n"
            "use crate::bootstrap;\n\n"
            "pub(crate) fn run(args: impl Iterator<Item = String>) -> ExitCode {\n"
            '    let input = args.collect::<Vec<_>>().join(" ");\n'
            '    let sample = if input.trim().is_empty() { "demo" } else { &input };\n'
            "    let runtime = bootstrap::build();\n"
            "    match runtime.normalize(sample) {\n"
            "        Ok(out) => {\n"
            '            println!("{out}");\n'
            "            ExitCode::SUCCESS\n"
            "        }\n"
            "        Err(err) => {\n"
            '            eprintln!("{err}");\n'
            "            ExitCode::from(2)\n"
            "        }\n"
            "    }\n"
            "}\n"
        ),
        f"crates/{c_cli}/src/app.rs": (
            f"use {mod_api}::request::LabelRequest;\n"
            f"use {mod_api}::router::dispatch_label;\n"
            f"use {mod_db}::MemoryStore;\n"
            f"use {mod_workflow}::LabelStore;\n\n"
            "#[derive(Debug)]\n"
            "pub(crate) struct StoreBridge(pub(crate) MemoryStore);\n\n"
            "impl LabelStore for StoreBridge {\n"
            f"    fn save(&self, label: &{mod_workflow}::Label) "
            "-> Result<(), String> {\n"
            "        self.0.record(label)\n"
            "    }\n"
            "}\n\n"
            "#[derive(Debug)]\n"
            "pub(crate) struct App {\n"
            "    store: StoreBridge,\n"
            "}\n\n"
            "impl App {\n"
            "    pub(crate) fn new(store: StoreBridge) -> Self {\n"
            "        Self { store }\n"
            "    }\n\n"
            "    pub(crate) fn normalize(&self, raw: &str) "
            "-> Result<String, String> {\n"
            "        let req = LabelRequest { label: raw.to_owned() };\n"
            "        let resp = dispatch_label(&self.store, &req)?;\n"
            "        Ok(resp.data.label)\n"
            "    }\n"
            "}\n"
        ),
        f"crates/{c_cli}/src/bootstrap.rs": (
            f"use {mod_db}::MemoryStore;\n\n"
            "use crate::app::{App, StoreBridge};\n\n"
            "pub(crate) fn build() -> App {\n"
            "    App::new(StoreBridge(MemoryStore))\n"
            "}\n"
        ),
        "README.md": (
            f"# {name}\n\n"
            "Rust Cargo Workspace 最小分层骨架（示例链为标签去空白，"
            "按实际业务替换）。\n\n"
            "```bash\n"
            f'cargo run -p {c_cli} -- " demo "\n'
            "make verify\n"
            "```\n"
        ),
        "AGENTS.md": (
            f"# {name} 工程约束\n\n"
            "- 分层与单向 DAG：新增 Crate 须同步登记根 `Cargo.toml` 的 "
            "`[workspace.metadata.engineering]`。\n"
            f"- 领域纯度：`{c_domain}` 禁止引入 Web/DB/异步运行时依赖；"
            f"数据库驱动仅限 `{c_db}` 单点声明。\n"
            "- 安全红线：全局 `#![forbid(unsafe_code)]`，"
            "生产代码禁止 `.unwrap()`/`.expect()`/`panic!()`。\n"
            "- 交付前执行 `make verify`（含 `cargo fmt`、`cargo clippy`、"
            "`cargo test` 与 `check_workspace_dag.py`）。\n"
            "- 接入本地 Plan/Session 协作时使用 "
            "`engineering-workspace/scripts/init_workspace.py --profile general`。\n"
        ),
    }
    # Re-export domain::Label from workflow so cli doesn't need direct domain dependency
    files[f"crates/{c_workflow}/src/lib.rs"] = (
        f"pub use {mod_domain}::{{DomainError, Label}};\n"
        f"use {mod_schemas}::LabelDto;\n\n"
        "/// Consumer-side persistence port implemented by the db crate.\n"
        "pub trait LabelStore {\n"
        "    fn save(&self, label: &Label) -> Result<(), String>;\n"
        "}\n\n"
        "pub fn normalize_label<S: LabelStore>(\n"
        "    store: &S,\n"
        "    raw: &str,\n"
        ") -> Result<LabelDto, DomainError> {\n"
        "    let label = Label::parse(raw)?;\n"
        "    let _ = store.save(&label);\n"
        "    Ok(label.to_dto())\n"
        "}\n"
    )
    return files


def write_files(root, files, dry_run):
    summary = {"target": str(root), "add": [], "keep": [], "conflict": []}
    for rel, content in sorted(files.items()):
        path = root / rel
        data = content.encode("utf-8")
        if not path.exists():
            summary["add"].append(rel)
        elif path.is_file() and path.read_bytes() == data:
            summary["keep"].append(rel)
        else:
            summary["conflict"].append(rel)
    print(json.dumps(summary, ensure_ascii=False))
    if summary["conflict"]:
        raise SystemExit("conflict: inspect existing files before initializing")
    if dry_run:
        return
    root.mkdir(parents=True, exist_ok=True)
    for rel in summary["add"]:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o644)
        with os.fdopen(fd, "wb") as handle:
            handle.write(files[rel].encode("utf-8"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", required=True, type=Path)
    p.add_argument("--name", required=True)
    p.add_argument("--prefix", default="app")
    p.add_argument("--edition", default="2021", choices=("2021", "2024"))
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    if not re.fullmatch(r"[a-z][a-z0-9_-]{0,40}", args.name):
        p.error("invalid --name")
    if not re.fullmatch(r"[a-z][a-z0-9-]{0,20}", args.prefix):
        p.error("invalid --prefix")
    root = safe(args.target)
    if root.is_relative_to(BASE) or BASE.is_relative_to(root):
        p.error("target overlaps skill")
    if root.exists() and any(root.iterdir()) and not (root / "Cargo.toml").is_file():
        p.error("target directory must be empty for initial Rust workspace")
    files = build_files(args.name, args.prefix, args.edition)
    write_files(root, files, args.dry_run)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
