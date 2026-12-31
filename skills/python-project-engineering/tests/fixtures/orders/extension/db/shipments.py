from db.connection import Connection


class Shipments:
    def __init__(self, db: Connection) -> None:
        self.db = db
        db.execute(
            "CREATE TABLE IF NOT EXISTS shipments (order_id TEXT PRIMARY KEY REFERENCES items(item_id))"
        )

    def exists(self, key: str) -> bool:
        return (
            self.db.execute(
                "SELECT 1 FROM shipments WHERE order_id=?", (key,)
            ).fetchone()
            is not None
        )

    def record(self, key: str) -> None:
        self.db.execute("INSERT INTO shipments VALUES (?)", (key,))
