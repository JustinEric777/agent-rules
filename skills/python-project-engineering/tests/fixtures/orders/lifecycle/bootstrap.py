from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from db.connection import open_connection
from db.orders import Orders
from db.repository import ItemRepository
from db.schema import initialize_schema
from db.shipments import Shipments
from db.states import States
from workflow.dispatch import OrderLifecycle
from workflow.orders import OrderService


def execute(path: Path, key: str, label: str | None) -> str:
    with open_connection(path) as connection:
        initialize_schema(connection)
        orders = Orders(ItemRepository(connection))
        service = OrderService(orders)
        return service.execute(key, label)


@contextmanager
def lifecycle(path: Path) -> Iterator[OrderLifecycle]:
    with open_connection(path) as connection:
        initialize_schema(connection)
        orders = OrderService(Orders(ItemRepository(connection)))
        shipments = Shipments(connection)
        states = States(connection)
        states.migrate()
        yield OrderLifecycle(orders, states, shipments)


def dispatch(path: Path, key: str) -> None:
    with lifecycle(path) as service:
        service.dispatch(key)
