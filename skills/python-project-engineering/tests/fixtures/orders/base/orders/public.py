"""Order invariants and the read-only snapshot."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Order:
    key: str
    label: str


def new_order(key: str, label: str, existing: Order | None) -> Order:
    if not key.strip() or not label.strip():
        raise ValueError("invalid order")
    if existing is not None:
        raise ValueError("duplicate order")
    return Order(key, label.strip())


def require(order: Order | None) -> Order:
    if order is None:
        raise ValueError("unknown order")
    return order
