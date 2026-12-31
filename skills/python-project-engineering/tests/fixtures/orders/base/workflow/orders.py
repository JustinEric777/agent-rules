from typing import Protocol

from orders.public import Order, new_order, require


class OrderRepository(Protocol):
    def load(self, key: str) -> Order | None: ...
    def insert(self, order: Order) -> None: ...


class OrderService:
    def __init__(self, orders: OrderRepository) -> None:
        self._orders = orders

    def register(self, key: str, label: str) -> Order:
        order = new_order(key, label, self._orders.load(key))
        self._orders.insert(order)
        return order

    def get(self, key: str) -> Order:
        return require(self._orders.load(key))

    def execute(self, key: str, label: str | None) -> str:
        order = self.get(key) if label is None else self.register(key, label)
        return order.label
