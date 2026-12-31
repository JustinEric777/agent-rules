#!/usr/bin/env python3
"""可复用 PostgreSQL db 模块的静态验证脚本。

脚本刻意保持通用：不导入目标项目，也不要求 PostgreSQL 可用。它只检查
本 skill 期望的 db 层结构和常见契约。
"""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path
import re
import sys


@dataclass
class Finding:
    level: str
    message: str


def main() -> int:
    parser = argparse.ArgumentParser(description="验证可复用 PostgreSQL db 模块。")
    parser.add_argument("--project-root", default=".", help="要验证的项目根目录。")
    parser.add_argument("--db-dir", default="db", help="相对项目根目录的 DB 模块目录。")
    parser.add_argument("--config", default="configs/db.yaml", help="相对项目根目录的 DB 配置路径。")
    parser.add_argument(
        "--schema-source",
        choices=("auto", "models", "migrations", "hybrid"),
        default="auto",
        help=(
            "Schema 主源：models 使用 SQLAlchemy models/initializer；migrations 使用迁移 SQL；"
            "hybrid 同时校验；auto 在 migrations 目录存在时选 hybrid，否则选 models。"
        ),
    )
    parser.add_argument("--require-pgvector", action="store_true", help="要求出现 pgvector model/migration 信号。")
    args = parser.parse_args()

    root = Path(args.project_root).resolve()
    db_dir = root / args.db_dir
    config_path = root / args.config
    schema_source = _resolve_schema_source(args.schema_source, db_dir / "migrations")

    findings: list[Finding] = [Finding("INFO", f"schema source: {schema_source}")]
    _check_required_files(db_dir, config_path, findings, schema_source=schema_source)
    _check_startup_adapter(db_dir / "init.py", findings)
    _check_schema_initializer(db_dir / "schema.py", findings)
    _check_model_exports(db_dir / "models", findings)
    if schema_source in {"migrations", "hybrid"}:
        _check_migrations(db_dir / "migrations", findings, require_pgvector=args.require_pgvector)
    _check_repositories(db_dir / "repositories", findings)
    _check_pgvector(
        db_dir,
        findings,
        require_pgvector=args.require_pgvector,
        schema_source=schema_source,
    )

    for finding in findings:
        print(f"{finding.level}: {finding.message}")

    errors = [finding for finding in findings if finding.level == "ERROR"]
    if errors:
        print(f"失败: {len(errors)} 个错误，{len(findings) - len(errors)} 个警告/信息")
        return 1
    print(f"通过: 无阻塞错误，共 {len(findings)} 条发现")
    return 0


def _resolve_schema_source(requested: str, migrations_dir: Path) -> str:
    if requested != "auto":
        return requested
    return "hybrid" if migrations_dir.exists() else "models"


def _check_required_files(
    db_dir: Path,
    config_path: Path,
    findings: list[Finding],
    *,
    schema_source: str,
) -> None:
    required = [
        config_path,
        db_dir / "config.py",
        db_dir / "connection.py",
        db_dir / "identifiers.py",
        db_dir / "schema.py",
        db_dir / "models" / "base.py",
        db_dir / "models" / "__init__.py",
    ]
    if schema_source in {"migrations", "hybrid"}:
        required.append(db_dir / "migrations" / "README.md")
    for path in required:
        if not path.exists():
            findings.append(Finding("ERROR", f"缺少必需的 db 模块文件: {path}"))
    if not (db_dir / "repositories").exists():
        findings.append(Finding("WARN", f"未找到 repositories 目录: {db_dir / 'repositories'}"))


def _check_startup_adapter(path: Path, findings: list[Finding]) -> None:
    if not path.exists():
        findings.append(Finding("INFO", f"未找到启动初始化薄适配: {path}；不需要启动时自动初始化时可接受"))
        return
    text = path.read_text(encoding="utf-8")
    upper = text.upper()
    if "initialize_database" not in text:
        findings.append(Finding("WARN", f"启动初始化薄适配未明显调用 initialize_database(): {path}"))
    forbidden = ["CREATE TABLE", "ALTER TABLE", "CREATE INDEX", "DROP TABLE", "TRUNCATE "]
    for marker in forbidden:
        if marker in upper:
            findings.append(Finding("ERROR", f"启动初始化薄适配不应直接执行 DDL: {path} 包含 {marker.strip()}"))


def _check_schema_initializer(path: Path, findings: list[Finding]) -> None:
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    if "def initialize_database" not in text:
        findings.append(Finding("ERROR", "db/schema.py 应定义 initialize_database()"))
    if "Base.metadata.create_all" not in text:
        findings.append(Finding("ERROR", "initialize_database 路径应调用 Base.metadata.create_all(engine)"))
    if "CREATE EXTENSION IF NOT EXISTS" not in text:
        findings.append(Finding("INFO", "schema initializer 没有 extension 创建逻辑；不需要 extensions 时这是可以接受的"))
    if "ALTER TABLE" in text and not any(marker in text for marker in ["information_schema", "pg_constraint", "pg_index"]):
        findings.append(Finding("WARN", "schema initializer 包含 ALTER TABLE；确认已先探测旧结构并保持幂等"))


def _check_model_exports(models_dir: Path, findings: list[Finding]) -> None:
    init_path = models_dir / "__init__.py"
    if not models_dir.exists() or not init_path.exists():
        return
    exported_imports = _imported_names(init_path)
    for model_file in sorted(models_dir.glob("*.py")):
        if model_file.name in {"__init__.py", "base.py"}:
            continue
        classes = _model_classes(model_file)
        if not classes:
            findings.append(Finding("WARN", f"model 文件没有 SQLAlchemy model class: {model_file}"))
            continue
        for class_name in classes:
            if class_name not in exported_imports:
                findings.append(Finding("ERROR", f"model {class_name} 未被 db/models/__init__.py 导入"))
    base_path = models_dir / "base.py"
    base_text = base_path.read_text(encoding="utf-8") if base_path.exists() else ""
    if "created_at" not in base_text or "updated_at" not in base_text:
        findings.append(Finding("WARN", "Base model 未同时定义 created_at 和 updated_at"))
    if "server_default" not in base_text:
        findings.append(Finding("WARN", "Base timestamps 通常应包含 DB-side server_default，以支持 raw SQL inserts"))


def _check_migrations(migrations_dir: Path, findings: list[Finding], *, require_pgvector: bool) -> None:
    if not migrations_dir.exists():
        findings.append(Finding("ERROR", f"缺少 migrations 目录: {migrations_dir}"))
        return
    sql_files = sorted(migrations_dir.glob("*.sql"))
    if not sql_files:
        findings.append(Finding("WARN", "未找到 migration SQL 文件"))
    for sql_file in sql_files:
        text = sql_file.read_text(encoding="utf-8")
        upper = text.upper()
        if not any(marker in upper for marker in ["CREATE TABLE", "ALTER TABLE", "CREATE INDEX"]):
            findings.append(Finding("WARN", f"migration 没有明显 schema 变更语句: {sql_file}"))
        if "created_at" in text and "DEFAULT now()" not in text:
            findings.append(Finding("WARN", f"migration 提到 created_at 但没有 DEFAULT now(): {sql_file}"))
        if "updated_at" in text and "DEFAULT now()" not in text:
            findings.append(Finding("WARN", f"migration 提到 updated_at 但没有 DEFAULT now(): {sql_file}"))
        if "ALTER TABLE" in upper and "IF EXISTS" not in upper and "IF NOT EXISTS" not in upper:
            findings.append(Finding("WARN", f"migration 包含 ALTER TABLE 但未看到 IF EXISTS/IF NOT EXISTS 幂等信号: {sql_file}"))
    if require_pgvector and not any("CREATE EXTENSION IF NOT EXISTS vector" in f.read_text(encoding="utf-8") for f in sql_files):
        findings.append(Finding("ERROR", "已要求 pgvector，但 migrations 未创建 vector extension"))


def _check_repositories(repositories_dir: Path, findings: list[Finding]) -> None:
    if not repositories_dir.exists():
        return
    for repo_file in sorted(repositories_dir.glob("*.py")):
        text = repo_file.read_text(encoding="utf-8")
        upper = text.upper()
        if "CREATE TABLE" in upper:
            findings.append(Finding("ERROR", f"repository 不应创建 tables: {repo_file}"))
        if "CREATE EXTENSION" in upper or "CREATE SCHEMA" in upper:
            findings.append(Finding("ERROR", f"repository 不应初始化 database prerequisites: {repo_file}"))
        if re.search(r"execute\(\s*f[\"']", text):
            findings.append(Finding("WARN", f"repository 使用 f-string SQL execute；确认只有已校验 identifiers 被插入: {repo_file}"))
        if "conn.commit()" not in text and any(word in upper for word in ["INSERT ", "UPDATE ", "DELETE "]):
            findings.append(Finding("WARN", f"repository 有写入语句但未看到 conn.commit(): {repo_file}"))
        if "FOR UPDATE SKIP LOCKED" in upper and not any(word in upper for word in ["STATUS", "CANCEL", "QUEUED"]):
            findings.append(Finding("WARN", f"repository 使用 SKIP LOCKED；确认 SQL where 条件限制了状态转移范围: {repo_file}"))
        if "SET LOCAL HNSW.EF_SEARCH" in upper and not re.search(r"int\(|max\(|min\(", text):
            findings.append(Finding("WARN", f"repository 设置 hnsw.ef_search；确认该值已规范化为受限整数: {repo_file}"))


def _check_pgvector(
    db_dir: Path,
    findings: list[Finding],
    *,
    require_pgvector: bool,
    schema_source: str,
) -> None:
    models_dir = db_dir / "models"
    migrations_dir = db_dir / "migrations"
    schema_path = db_dir / "schema.py"
    model_text = "\n".join(path.read_text(encoding="utf-8") for path in models_dir.glob("*.py")) if models_dir.exists() else ""
    migration_text = "\n".join(path.read_text(encoding="utf-8") for path in migrations_dir.glob("*.sql")) if migrations_dir.exists() else ""
    schema_text = schema_path.read_text(encoding="utf-8") if schema_path.exists() else ""
    has_model_vector = "Vector(" in model_text or "pgvector" in model_text
    has_migration_vector = " vector(" in migration_text.lower() or "CREATE EXTENSION IF NOT EXISTS vector" in migration_text
    has_initializer_vector = "CREATE EXTENSION IF NOT EXISTS vector" in schema_text
    if require_pgvector and not has_model_vector:
        findings.append(Finding("ERROR", "已要求 pgvector，但 models 未声明 Vector 字段"))
    if schema_source in {"models", "hybrid"} and has_model_vector and not has_initializer_vector:
        findings.append(Finding("ERROR", "models 声明了 pgvector 字段，但 schema initializer 未幂等创建 vector extension"))
    if schema_source in {"migrations", "hybrid"} and has_model_vector and not has_migration_vector:
        findings.append(Finding("ERROR", "models 声明了 pgvector 字段，但 migrations 未体现 vector 支持"))
    if schema_source in {"migrations", "hybrid"} and has_migration_vector and not has_model_vector:
        findings.append(Finding("WARN", "migrations 体现了 vector 支持，但 models 未声明 pgvector 字段"))


def _imported_names(path: Path) -> set[str]:
    names: set[str] = set()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return names
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                names.add(alias.asname or alias.name)
    return names


def _model_classes(path: Path) -> list[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except SyntaxError:
        return []
    classes: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and _has_tablename(node):
            classes.append(node.name)
    return classes


def _has_tablename(node: ast.ClassDef) -> bool:
    for stmt in node.body:
        if isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                if isinstance(target, ast.Name) and target.id == "__tablename__":
                    return True
    return False


if __name__ == "__main__":
    sys.exit(main())
