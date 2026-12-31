from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts/validate_db_module.py"
SPEC = importlib.util.spec_from_file_location("postgresql_db_validator", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
VALIDATOR = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VALIDATOR
SPEC.loader.exec_module(VALIDATOR)


def test_auto_schema_source_uses_models_without_migrations(tmp_path: Path) -> None:
    assert VALIDATOR._resolve_schema_source("auto", tmp_path / "migrations") == "models"
    (tmp_path / "migrations").mkdir()
    assert VALIDATOR._resolve_schema_source("auto", tmp_path / "migrations") == "hybrid"


def test_models_source_does_not_require_migrations(tmp_path: Path) -> None:
    db_dir = tmp_path / "db"
    config_path = tmp_path / "configs" / "db.yaml"
    required = [
        config_path,
        db_dir / "config.py",
        db_dir / "connection.py",
        db_dir / "identifiers.py",
        db_dir / "schema.py",
        db_dir / "models" / "base.py",
        db_dir / "models" / "__init__.py",
    ]
    for path in required:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    findings: list[object] = []
    VALIDATOR._check_required_files(
        db_dir,
        config_path,
        findings,
        schema_source="models",
    )
    assert not [finding for finding in findings if finding.level == "ERROR"]

    findings = []
    VALIDATOR._check_required_files(
        db_dir,
        config_path,
        findings,
        schema_source="migrations",
    )
    assert any("migrations/README.md" in finding.message for finding in findings)


def test_models_source_checks_pgvector_in_initializer(tmp_path: Path) -> None:
    db_dir = tmp_path / "db"
    models_dir = db_dir / "models"
    models_dir.mkdir(parents=True)
    (models_dir / "embedding.py").write_text("embedding = Vector(3)\n", encoding="utf-8")
    (db_dir / "schema.py").write_text(
        'DDL = "CREATE EXTENSION IF NOT EXISTS vector"\n',
        encoding="utf-8",
    )

    findings: list[object] = []
    VALIDATOR._check_pgvector(
        db_dir,
        findings,
        require_pgvector=True,
        schema_source="models",
    )
    assert not [finding for finding in findings if finding.level == "ERROR"]

    findings = []
    VALIDATOR._check_pgvector(
        db_dir,
        findings,
        require_pgvector=True,
        schema_source="hybrid",
    )
    assert any("migrations" in finding.message for finding in findings)
