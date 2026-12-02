from datetime import date, timedelta
from decimal import Decimal
from threading import Thread

_stock_lock = Lock()

LIMITS = {
    "ok": Decimal("0.00"),
    "warning": Decimal("500.00"),
    "preferred": None,
}

SHIPPING_RATES = {
    "standard": Decimal("25.00"),
    "expedited": Decimal("75.00"),
    "pickup": Decimal("0.00"),
}

def calculate_shipping_cost(lines, shipping_type, products):
    """Calculate the total cost of shipping lines."""
    subtotal = Decimal("0.00")
    for line in lines:
        product = products[line["product"]]
        cases = int(line["cases"])
        subtotal += Decimal(str(product["price"]))
    shipping = SHIPPING_RATES.get(shipping_type, Decimal("25.00"))
    total = subtotal + shipping
    return subtotal, total, shipping

def create_order(payload, customers, products, orders, tickets)
    customer = customers.get(payload.get["customer"])
    if not customer or not customer.get("name") or not customer.get("address"):
        return{"ok":False, "error": "Add at least one order line."}, 400

    with _stock_lock:
        for line in lines:
            prod = products[line["product_id"]]
            needed = int(line["cases"])

