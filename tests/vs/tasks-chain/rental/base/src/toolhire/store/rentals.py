"""Rentals, their payments and the closed days."""
import sqlite3

from toolhire.errors import HireError
from toolhire.rules import availability, dates, late, pricing
from toolhire.store import audit, customers, tools


def get(conn, rental_id):
    row = conn.execute("SELECT r.*, t.code AS code, t.name AS tool_name, c.name AS customer_name "
                       "FROM rentals r JOIN tools t ON t.id = r.tool_id JOIN customers c ON c.id = r.customer_id "
                       "WHERE r.id = ?", (rental_id,)).fetchone()
    if row is None:
        raise HireError("no rental %s" % rental_id)
    return row


def out(conn, customer_id, code, day, days):
    customer = customers.get(conn, customer_id)
    if customer["blocked"]:
        raise HireError("customer %s is blocked" % customer_id)
    tool = tools.get(conn, code)
    availability.require_free(conn, tool)
    price = pricing.rental_price(tool["day_cents"], tool["week_cents"], days)
    due = dates.add_days(day, days - 1)
    new = conn.execute("INSERT INTO rentals (customer_id, tool_id, out_date, due_date, price_cents) "
                       "VALUES (?, ?, ?, ?, ?)", (customer_id, tool["id"], day.isoformat(), due.isoformat(), price)).lastrowid
    audit.record(conn, "rental", new, "out", tool=code, due=due.isoformat(), price=price)
    return new


def closed(conn):
    return {dates.parse(row["date"]) for row in conn.execute("SELECT date FROM closed_days")}


def fee_on(conn, cfg, rental, day):
    """The late fee of an open rental if it came back on that day."""
    tool = tools.get(conn, rental["code"])
    return late.late_fee(tool["day_cents"], cfg.late_percent, cfg.grace_days, dates.parse(rental["due_date"]), day,
                         closed(conn))


def give_back(conn, cfg, rental_id, day):
    rental = get(conn, rental_id)
    if rental["return_date"] is not None:
        raise HireError("rental %s is already back" % rental_id)
    if day < dates.parse(rental["out_date"]):
        raise HireError("a tool cannot come back before it went out")
    fee = fee_on(conn, cfg, rental, day)
    conn.execute("UPDATE rentals SET return_date = ?, late_cents = ? WHERE id = ?", (day.isoformat(), fee, rental_id))
    audit.record(conn, "rental", rental_id, "return", returned=day.isoformat(), late=fee)
    return fee


def paid(conn, rental_id):
    return conn.execute("SELECT COALESCE(SUM(cents), 0) FROM payments WHERE rental_id = ?", (rental_id,)).fetchone()[0]


def owed(conn, rental_id):
    """What is still to pay on a rental."""
    rental = get(conn, rental_id)
    return rental["price_cents"] + rental["late_cents"] - paid(conn, rental_id)


def pay(conn, rental_id, cents, day):
    if cents <= 0:
        raise HireError("a payment is more than zero")
    left = owed(conn, rental_id)
    if cents > left:
        raise HireError("that is more than the %d cents still owed" % left)
    conn.execute("INSERT INTO payments (rental_id, date, cents) VALUES (?, ?, ?)", (rental_id, day.isoformat(), cents))
    audit.record(conn, "rental", rental_id, "pay", amount=cents)


def open_rentals(conn):
    return conn.execute("SELECT r.id FROM rentals r WHERE r.return_date IS NULL ORDER BY r.due_date, r.id").fetchall()


def add_closed(conn, day, note):
    try:
        conn.execute("INSERT INTO closed_days (date, note) VALUES (?, ?)", (day.isoformat(), note))
    except sqlite3.IntegrityError:
        raise HireError("%s is already a closed day" % day.isoformat())
    audit.record(conn, "closed_day", int(day.strftime("%Y%m%d")), "create", date=day.isoformat())


def closed_listing(conn):
    return conn.execute("SELECT * FROM closed_days ORDER BY date").fetchall()
