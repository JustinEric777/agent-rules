"""The absence of a terminal state means pending for an existing order."""

from dataclasses import dataclass
from enum import StrEnum

from orders.public import Order


class Status(StrEnum):
    PENDING = "pending"
    SHIPPED = "shipped"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class OrderState:
    order: Order
    status: Status

    def cancel(self) -> "OrderState":
        if self.status == Status.SHIPPED:
            raise ValueError("already shipped")
        if self.status == Status.CANCELLED:
            raise ValueError("already cancelled")
        return OrderState(self.order, Status.CANCELLED)

    def mark_shipped(self) -> "OrderState":
        if self.status == Status.CANCELLED:
            raise ValueError("already cancelled")
        if self.status == Status.SHIPPED:
            raise ValueError("already shipped")
        return OrderState(self.order, Status.SHIPPED)
