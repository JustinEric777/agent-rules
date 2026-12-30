from __future__ import annotations

from pathlib import Path

from .connection import Connection

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def initialize_schema(connection: Connection) -> None:
    connection.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
