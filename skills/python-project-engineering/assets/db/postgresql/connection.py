from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from psycopg import Connection, connect


@contextmanager
def open_connection(dsn: str) -> Iterator[Connection]:
    with connect(dsn) as connection:
        yield connection
