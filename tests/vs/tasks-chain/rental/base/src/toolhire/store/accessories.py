"""Bits, blades and hoses that go along with a tool. Lending one costs nothing; the shop wants it back."""
import sqlite3

from toolhire.errors import HireError
from toolhire.rules import checks
from toolhire.store import audit, rentals, tools


def add(conn, code, name, group_name, owned):
    code = checks.name(code, "an accessory").upper()
    name = checks.name(name, "an accessory")
    group_id = tools.group(conn, group_name)["id"]
    checks.positive(owned, "the number the shop has")
    try:
        new = conn.execute("INSERT INTO accessories (code, name, group_id, owned) VALUES (?, ?, ?, ?)",
                           (code, name, group_id, owned)).lastrowid
    except sqlite3.IntegrityError:
        raise HireError("there is already an accessory %s" % code)
    audit.record(conn, "accessory", new, "create", code=code, owned=owned)
    return new


def get(conn, code):
    row = conn.execute("SELECT * FROM accessories WHERE code = ?", (code.upper(),)).fetchone()
    if row is None:
        raise HireError("no accessory %s" % code)
    return row


def lent(conn, accessory_id):
    return conn.execute("SELECT COALESCE(SUM(count - returned - lost), 0) FROM accessory_loans WHERE accessory_id = ?",
                        (accessory_id,)).fetchone()[0]


def lend(conn, rental_id, code, count=1):
    accessory = get(conn, code)
    rental = rentals.get(conn, rental_id)
    if rental["return_date"] is not None:
        raise HireError("rental %s is already back" % rental_id)
    group_id = tools.get(conn, rental["code"])["group_id"]
    if group_id != accessory["group_id"]:
        raise HireError("%s does not fit tool %s" % (accessory["name"], rental["code"]))
    checks.positive(count, "the count")
    free = accessory["owned"] - lent(conn, accessory["id"])
    if count > free:
        raise HireError("only %d of %s on the shelf" % (free, accessory["code"]))
    conn.execute("INSERT INTO accessory_loans (rental_id, accessory_id, count) VALUES (?, ?, ?)",
                 (rental_id, accessory["id"], count))
    audit.record(conn, "accessory", accessory["id"], "lend", rental=rental_id, count=count)


def _settle(conn, rental_id, code, count, column):
    accessory = get(conn, code)
    checks.positive(count, "the count")
    loans = conn.execute("SELECT * FROM accessory_loans WHERE rental_id = ? AND accessory_id = ? ORDER BY id",
                         (rental_id, accessory["id"])).fetchall()
    open_count = sum(loan["count"] - loan["returned"] - loan["lost"] for loan in loans)
    if count > open_count:
        raise HireError("rental %s has %d of %s" % (rental_id, open_count, accessory["code"]))
    left = count
    for loan in loans:
        take = min(left, loan["count"] - loan["returned"] - loan["lost"])
        if take:
            conn.execute("UPDATE accessory_loans SET %s = %s + ? WHERE id = ?" % (column, column), (take, loan["id"]))
            left -= take
    return accessory


def take_back(conn, rental_id, code, count=1):
    accessory = _settle(conn, rental_id, code, count, "returned")
    audit.record(conn, "accessory", accessory["id"], "return", rental=rental_id, count=count)


def write_off(conn, rental_id, code, count=1):
    accessory = _settle(conn, rental_id, code, count, "lost")
    conn.execute("UPDATE accessories SET owned = owned - ? WHERE id = ?", (count, accessory["id"]))
    audit.record(conn, "accessory", accessory["id"], "lost", rental=rental_id, count=count)


def listing(conn):
    return conn.execute("SELECT a.*, g.name AS group_name FROM accessories a JOIN tool_groups g ON g.id = a.group_id "
                        "ORDER BY g.name, a.code").fetchall()


def missing(conn):
    """Accessories not yet back from rentals whose tool is."""
    return conn.execute("SELECT l.rental_id, a.code, a.name, l.count - l.returned - l.lost AS open_count "
                        "FROM accessory_loans l JOIN accessories a ON a.id = l.accessory_id "
                        "JOIN rentals r ON r.id = l.rental_id "
                        "WHERE r.return_date IS NOT NULL AND l.count - l.returned - l.lost > 0 "
                        "ORDER BY l.rental_id, a.code").fetchall()
