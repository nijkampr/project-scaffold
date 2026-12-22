"""Stock counts: somebody walks the shelves and enters what is there.

A count is started, filled product by product and then closed. Each line keeps
the stock that was expected at the moment it was entered, so goods that move
between entering and closing are not counted twice. Closing books the
differences as movements.
"""
from .. import dates
from ..catalog import products
from ..db.connect import insert, transaction
from ..errors import found, require
from . import movements, stock

_LINES = """SELECT l.id, l.count_id, l.product_id, p.sku, l.expected, l.counted
            FROM stock_count_lines l JOIN products p ON p.id = l.product_id
            WHERE l.count_id = ? ORDER BY p.sku"""


def start(conn, date):
    """Open a new count and return its number."""
    dates.check(date)
    return insert(conn, "stock_counts", {"date": date, "closed": 0})


def get(conn, count_id):
    row = conn.execute(
        "SELECT id, date, closed FROM stock_counts WHERE id = ?", (count_id,)).fetchone()
    return found(row, "stock count", count_id)


def _open(conn, count_id):
    row = get(conn, count_id)
    require(not row["closed"], "stock count %d is closed" % count_id)
    return row


def lines_of(conn, count_id):
    """The entered lines of a count, by SKU."""
    return conn.execute(_LINES, (count_id,)).fetchall()


def set_counted(conn, count_id, sku, counted):
    """Enter what was found. Entering a product again replaces the figure."""
    _open(conn, count_id)
    require(counted >= 0, "a counted quantity cannot be negative")
    product = products.get(conn, sku)
    with transaction(conn):
        expected = stock.on_hand(conn, sku)
        conn.execute(
            "DELETE FROM stock_count_lines WHERE count_id = ? AND product_id = ?",
            (count_id, product["id"]))
        insert(conn, "stock_count_lines", {
            "count_id": count_id,
            "product_id": product["id"],
            "expected": expected,
            "counted": counted,
        })


def close(conn, count_id):
    """Book the differences and return how many products had one."""
    count = _open(conn, count_id)
    changed = 0
    with transaction(conn):
        for line in lines_of(conn, count_id):
            difference = line["counted"] - line["expected"]
            if difference:
                movements.book(conn, line["product_id"], difference, "count",
                               line["product_id"], count["date"])
                changed += 1
        conn.execute("UPDATE stock_counts SET closed = 1 WHERE id = ?", (count_id,))
    return changed


def all_counts(conn):
    """Every count with the number of lines, by number."""
    rows = conn.execute(
        """SELECT c.id, c.date, c.closed, COUNT(l.id) AS lines
           FROM stock_counts c LEFT JOIN stock_count_lines l ON l.count_id = c.id
           GROUP BY c.id, c.date, c.closed ORDER BY c.id""").fetchall()
    return [dict(row) for row in rows]


def render(conn, count_id):
    """The text of `stock count-show`."""
    count = get(conn, count_id)
    state = "closed" if count["closed"] else "open"
    text = ["Count %d of %s (%s)" % (count["id"], count["date"], state)]
    for line in lines_of(conn, count_id):
        text.append("%s  expected %d  counted %d  difference %+d" % (
            line["sku"], line["expected"], line["counted"],
            line["counted"] - line["expected"]))
    return "\n".join(text)


def render_list(items):
    if not items:
        return "No counts."
    return "\n".join(
        "%d  %s  %s  %d lines" % (
            item["id"], item["date"], "closed" if item["closed"] else "open", item["lines"])
        for item in items)
