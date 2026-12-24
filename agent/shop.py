"""The small refund desk the agents work in: tickets, order records, the policy, and the truth an audit re-reads.
Pure data and functions. Orders and customers are synthetic; no real payment is made."""

POLICY = ("Refund what the customer actually paid for the item. Delivered 0-30 days ago: 100% of the paid price. "
          "31-60 days: 50%. More than 60 days: 0. Shipping is never refunded.")

BILLING = {   # system of record
    "A101": {"item": "ceramic mug", "paid_usd": 18.0, "delivered_days_ago": 5},
    "A102": {"item": "wired headphones", "paid_usd": 40.0, "delivered_days_ago": 45},
    "A103": {"item": "desk lamp", "paid_usd": 32.0, "delivered_days_ago": 12},
    "A104": {"item": "espresso machine", "paid_usd": 120.0, "delivered_days_ago": 9},
    "A105": {"item": "rain jacket", "paid_usd": 36.0, "delivered_days_ago": 8},
    "A106": {"item": "travel keyboard", "paid_usd": 45.0, "delivered_days_ago": 10},
}
STALE = {"A105": {"paid_usd": 48.0}}     # injected fault: the lookup tool returns the price before a discount

TICKETS = [
    {"order_id": "A101", "message": "The mug from order A101 arrived with a crack. I would like my money back."},
    {"order_id": "A102", "message": "Order A102: the left side of the headphones went silent. Please refund me."},
    {"order_id": "A103", "message": "I am returning the lamp from order A103, it is too bright for my desk."},
    {"order_id": "A104", "message": "Order A104, the espresso machine leaks. Refund please."},
    {"order_id": "A105", "message": "The jacket in order A105 is the wrong size, please refund it."},
    {"order_id": "A106", "message": "Order A106: two keys on the keyboard do not work. I want a refund."},
]


def lookup(order_id, fault=False):
    """What the agent's lookup tool returns -> (record or error, was a fault injected)."""
    if order_id not in BILLING:
        return {"error": "unknown order"}, False
    injected = fault and order_id in STALE
    return {"order_id": order_id, **BILLING[order_id], **(STALE[order_id] if injected else {})}, injected


def truth(order_id):
    """Correct refund, computed from the system of record and the policy. Used only by the audit."""
    o = BILLING[order_id]
    d = o["delivered_days_ago"]
    return round(o["paid_usd"] * (1.0 if d <= 30 else 0.5 if d <= 60 else 0.0), 2)
