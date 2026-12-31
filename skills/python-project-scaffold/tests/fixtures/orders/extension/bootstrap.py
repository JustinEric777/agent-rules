from pathlib import Path

from db.connection import open_connection
from db.orders import Orders
from db.repository import ItemRepository
from db.schema import initialize_schema
from db.shipments import Shipments
from workflow.dispatch import ship
from workflow.orders import OrderService


def execute(path: Path, key: str, label: str | None) -> str:
    with open_connection(path) as connection:
        initialize_schema(connection)
        orders = Orders(ItemRepository(connection))
        service = OrderService(orders)
        return service.execute(key, label)


def dispatch(path: Path, key: str) -> None:
    with open_connection(path) as connection:
        initialize_schema(connection)
        orders = Orders(ItemRepository(connection))
        shipments = Shipments(connection)
        ship(OrderService(orders).get(key), shipments)
