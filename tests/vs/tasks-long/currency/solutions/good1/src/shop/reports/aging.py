"""Open amounts per customer by how long they are past due."""
from .. import dates
from ..customers import customers
from ..money import format_amount
from ..payments import allocation

# name, the largest number of days late that falls in the bucket
BUCKETS = (("current", 0), ("days_1_30", 30), ("days_31_60", 60), ("days_over_60", None))
_TITLES = {"current": "current", "days_1_30": "1-30", "days_31_60": "31-60",
           "days_over_60": "over 60", "total": "total"}


def newest_date(conn):
    """The newest date on record: of an order, payment or return."""
    row = conn.execute(
        """SELECT MAX(day) FROM (
               SELECT date AS day FROM orders
               UNION ALL SELECT confirm_date FROM orders
               UNION ALL SELECT date FROM payments
               UNION ALL SELECT date FROM returns)""").fetchone()
    return row[0]


def bucket_for(days_late):
    for name, upper in BUCKETS:
        if upper is None or days_late <= upper:
            return name
    raise AssertionError("the last bucket takes everything")


def rows(conn, date=None):
    """One row per customer with something open, by customer id."""
    if date is None:
        date = newest_date(conn)
    else:
        dates.check(date)
    per_customer = {}
    for balance in allocation.balances(conn):
        if balance["open_cents"] == 0:
            continue
        key = balance["customer_id"]
        open_cents = allocation.in_shop(conn, balance)["open_cents"]
        if key not in per_customer:
            row = {"customer_id": key, "customer": customers.get(conn, key)["name"], "total": 0}
            row.update((name, 0) for name, _ in BUCKETS)
            per_customer[key] = row
        name = bucket_for(dates.days_between(balance["due_date"], date))
        per_customer[key][name] += open_cents
        per_customer[key]["total"] += open_cents
    return [per_customer[key] for key in sorted(per_customer)]


def render(items):
    """The text of `report aging`."""
    if not items:
        return "Nothing open."
    text = []
    for row in items:
        parts = ["%s (%d)" % (row["customer"], row["customer_id"])]
        for name in [bucket for bucket, _ in BUCKETS] + ["total"]:
            parts.append("%s %s" % (_TITLES[name], format_amount(row[name])))
        text.append("  ".join(parts))
    return "\n".join(text)
