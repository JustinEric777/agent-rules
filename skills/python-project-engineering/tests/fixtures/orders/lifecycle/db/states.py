from db.connection import Connection
from orders.lifecycle import OrderState, Status
from orders.public import Order


class States:
    def __init__(self, connection: Connection) -> None:
        self.connection = connection

    def migrate(self) -> None:
        # Only legacy shipments have no state row. Migrate in the same transaction.
        self.connection.execute(
            "CREATE TABLE IF NOT EXISTS order_states ("
            "order_id TEXT PRIMARY KEY NOT NULL REFERENCES items(item_id), "
            "status TEXT NOT NULL CHECK(status IN ('shipped','cancelled')))"
        )
        if self.connection.execute(
            "SELECT 1 FROM shipments s JOIN order_states o USING(order_id) "
            "WHERE o.status != 'shipped' LIMIT 1"
        ).fetchone():
            raise RuntimeError("conflicting shipment state")
        self.connection.execute(
            "INSERT INTO order_states SELECT s.order_id, 'shipped' FROM shipments s "
            "LEFT JOIN order_states o USING(order_id) WHERE o.order_id IS NULL"
        )

    def load(self, order: Order) -> OrderState:
        row = self.connection.execute(
            "SELECT status FROM order_states WHERE order_id=?", (order.key,)
        ).fetchone()
        return OrderState(order, Status(row[0]) if row else Status.PENDING)

    def save(self, state: OrderState) -> None:
        self.connection.execute(
            "INSERT INTO order_states (order_id,status) VALUES (?,?)",
            (state.order.key, state.status.value),
        )
