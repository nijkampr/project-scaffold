"""What was bought from each supplier in a period, in EUR.

Each invoice counts on its own date with its value at the stored rate.
"""
from .. import dates
from ..money import format_amount
from ..purchasing import invoices, suppliers


def rows(conn, start, end):
    """Invoices and their EUR value per supplier, by supplier number."""
    dates.check_range(start, end)
    result = {}
    for invoice in invoices.all_invoices(conn):
        if not start <= invoice["date"] <= end:
            continue
        key = invoice["supplier_id"]
        if key not in result:
            result[key] = {"supplier_id": key, "supplier": suppliers.get(conn, key)["name"],
                           "invoices": 0, "shop_cents": 0}
        result[key]["invoices"] += 1
        result[key]["shop_cents"] += invoices.totals(conn, invoice["id"])["shop_cents"]
    return [result[key] for key in sorted(result)]


def render(items):
    if not items:
        return "No purchases."
    text = [
        "%s  invoices %d  %s" % (row["supplier"], row["invoices"],
                                 format_amount(row["shop_cents"]))
        for row in items
    ]
    text.append("Total %s" % format_amount(sum(row["shop_cents"] for row in items)))
    return "\n".join(text)
