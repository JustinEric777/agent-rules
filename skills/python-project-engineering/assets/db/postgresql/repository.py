from __future__ import annotations

from dataclasses import dataclass

from .connection import Connection


@dataclass(frozen=True)
class Item:
    item_id: str
    label: str


class ItemRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def add(self, item: Item) -> None:
        self._connection.execute(
            "INSERT INTO items (item_id, label) VALUES (%s, %s)",
            (item.item_id, item.label),
        )

    def get(self, item_id: str) -> Item | None:
        row = self._connection.execute(
            "SELECT item_id, label FROM items WHERE item_id = %s",
            (item_id,),
        ).fetchone()
        return None if row is None else Item(*row)
