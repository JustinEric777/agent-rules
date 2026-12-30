from db.repository import Item, ItemRepository
from orders.public import Order


class Orders:
    def __init__(self, items: ItemRepository) -> None:
        self.items = items

    def load(self, key: str) -> Order | None:
        row = self.items.get(key)
        return Order(row.item_id, row.label) if row else None

    def insert(self, order: Order) -> None:
        self.items.add(Item(order.key, order.label))
