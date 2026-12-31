from fulfillment.public import dispatch
from orders.public import Order
from workflow.shipping import Shipments


def ship(order: Order, shipments: Shipments) -> None:
    shipments.record(dispatch(order, shipments.exists(order.key)))
