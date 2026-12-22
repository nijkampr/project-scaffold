"""The statement of account: all confirmed orders of one customer."""
from ..customers import customers
from ..money import format_amount
from ..payments import allocation
from . import layout

_AMOUNTS = ("gross_cents", "paid_cents", "credited_cents", "open_cents", "refund_cents")


def data(conn, customer_id):
    """The balance of every confirmed order, in its own currency, and the sums in EUR."""
    customers.get(conn, customer_id)
    rows = allocation.balances(conn, customer_id)
    converted = [allocation.in_shop(conn, row) for row in rows]
    sums = {name: sum(row[name] for row in rows if row["currency"] == "EUR") for name in _AMOUNTS}
    return {"customer_id": customer_id, "rows": rows, "totals": sums}


def render(conn, cfg, customer_id):
    """The text of the statement."""
    statement = data(conn, customer_id)
    text = layout.letter_head(cfg, "Statement of account")
    text.append("")
    text.extend(layout.recipient(conn, customer_id))
    text.append("")
    rows = [["Invoice", "Date", "Due", "Total", "Paid", "Credited", "Open"]]
    for row in statement["rows"]:
        rows.append([
            layout.invoice_number(row["order_id"]), row["confirm_date"], row["due_date"],
            format_amount(row["gross_cents"], row["currency"]),
            format_amount(row["paid_cents"], row["currency"]),
            format_amount(row["credited_cents"], row["currency"]),
            format_amount(row["open_cents"], row["currency"]),
        ])
    text.extend(layout.columns(rows, right=(3, 4, 5, 6)))
    text.append("")
    sums = statement["totals"]
    text.append(layout.label("Invoiced", format_amount(sums["gross_cents"])))
    text.append(layout.label("Paid", format_amount(sums["paid_cents"])))
    text.append(layout.label("Credited", format_amount(sums["credited_cents"])))
    text.append(layout.label("Total open", format_amount(sums["open_cents"])))
    if sums["refund_cents"]:
        text.append(layout.label("We owe you", format_amount(sums["refund_cents"])))
    return "\n".join(text)
