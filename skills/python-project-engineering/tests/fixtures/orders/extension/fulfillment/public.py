from orders.public import Order


def dispatch(order: Order, shipped: bool) -> str:
    if shipped:
        raise ValueError("already shipped")
    return order.key
