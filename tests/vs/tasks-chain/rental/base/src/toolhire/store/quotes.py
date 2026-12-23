"""Prices quoted before a tool goes out. A quote holds its price for a fixed time; it books nothing."""
from toolhire.errors import HireError
from toolhire.rules import checks, dates, pricing
from toolhire.store import audit, customers, tools

HOLDS_DAYS = 14


def make(conn, customer_id, code, day, days):
    customers.get(conn, customer_id)
    tool = tools.get(conn, code)
    if tool["retired"]:
        raise HireError("tool %s is retired" % code)
    price = pricing.rental_price(tool["day_cents"], tool["week_cents"], days)
    until = dates.add_days(day, HOLDS_DAYS)
    new = conn.execute("INSERT INTO quotes (customer_id, tool_id, made, valid_until, days, price_cents) "
                       "VALUES (?, ?, ?, ?, ?, ?)",
                       (customer_id, tool["id"], day.isoformat(), until.isoformat(), days, price)).lastrowid
    audit.record(conn, "quote", new, "make", tool=code, days=days, price=price)
    return new


def get(conn, quote_id):
    row = conn.execute("SELECT q.*, t.code AS code, t.name AS tool_name, c.name AS customer_name, c.street AS street, "
                       "c.town AS town FROM quotes q JOIN tools t ON t.id = q.tool_id "
                       "JOIN customers c ON c.id = q.customer_id WHERE q.id = ?", (quote_id,)).fetchone()
    if row is None:
        raise HireError("no quote %s" % quote_id)
    return row


def withdraw(conn, quote_id, why):
    get(conn, quote_id)
    why = checks.name(why, "withdrawing a quote: the reason")
    conn.execute("UPDATE quotes SET withdrawn = 1 WHERE id = ?", (quote_id,))
    audit.record(conn, "quote", quote_id, "withdraw", why=why)


def holding(conn, day):
    """Quotes that still stand on that day."""
    return conn.execute("SELECT q.id FROM quotes q WHERE q.withdrawn = 0 AND q.valid_until >= ? AND q.made <= ? "
                        "ORDER BY q.valid_until, q.id", (day.isoformat(), day.isoformat())).fetchall()
