from typing import Protocol

from fulfillment.public import dispatch as prepare_shipment
from orders.lifecycle import OrderState
from orders.public import Order
from workflow.orders import OrderService
from workflow.shipping import Shipments


class StateRepository(Protocol):
    def load(self, order: Order) -> OrderState: ...
    def save(self, state: OrderState) -> None: ...


class OrderLifecycle:
    def __init__(
        self, orders: OrderService, states: StateRepository, shipments: Shipments
    ) -> None:
        self.orders = orders
        self.states = states
        self.shipments = shipments

    def get(self, key: str) -> OrderState:
        return self.states.load(self.orders.get(key))

    def cancel(self, key: str) -> None:
        self.states.save(self.get(key).cancel())

    def dispatch(self, key: str) -> None:
        state = self.get(key).mark_shipped()
        self.states.save(state)
        self.shipments.record(prepare_shipment(state.order, self.shipments.exists(key)))
