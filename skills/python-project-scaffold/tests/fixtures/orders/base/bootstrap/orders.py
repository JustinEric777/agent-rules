from pathlib import Path

from db.connection import open_connection
from db.orders import Orders
from db.repository import ItemRepository
from db.schema import initialize_schema
from workflow.orders import OrderService


def execute(path: Path, key: str, label: str | None) -> str:
    with open_connection(path) as connection:
        initialize_schema(connection)
        orders = Orders(ItemRepository(connection))
        service = OrderService(orders)
        return (
            service.get(key) if label is None else service.register(key, label)
        ).label
