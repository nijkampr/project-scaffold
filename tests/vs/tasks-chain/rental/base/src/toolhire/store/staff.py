"""The people of the shop and their shifts."""
import sqlite3

from toolhire.errors import HireError
from toolhire.rules import checks, shifts
from toolhire.store import audit

ROLES = ("counter", "workshop", "driver")


def add(conn, name, role):
    name = checks.name(name, "a member of staff")
    checks.one_of(role, ROLES, "the role")
    try:
        new = conn.execute("INSERT INTO staff (name, role) VALUES (?, ?)", (name, role)).lastrowid
    except sqlite3.IntegrityError:
        raise HireError("there is already somebody called %s" % name)
    audit.record(conn, "staff", new, "create", name=name, role=role)
    return new


def get(conn, staff_id):
    row = conn.execute("SELECT * FROM staff WHERE id = ?", (staff_id,)).fetchone()
    if row is None:
        raise HireError("no member of staff %s" % staff_id)
    return row


def listing(conn, role=None):
    sql, values = "SELECT * FROM staff WHERE active = 1", ()
    if role is not None:
        sql, values = sql + " AND role = ?", (role,)
    return conn.execute(sql + " ORDER BY name", values).fetchall()


def leave(conn, staff_id, day):
    """Somebody who leaves keeps the shifts worked; shifts after the last day are taken off the roster."""
    get(conn, staff_id)
    conn.execute("UPDATE staff SET active = 0 WHERE id = ?", (staff_id,))
    gone = conn.execute("UPDATE shifts SET cancelled = 1 WHERE staff_id = ? AND date > ?",
                        (staff_id, day.isoformat())).rowcount
    audit.record(conn, "staff", staff_id, "leave", last=day.isoformat(), shifts=gone)
    return gone


def plan(conn, staff_id, day, start, end):
    person = get(conn, staff_id)
    if not person["active"]:
        raise HireError("%s no longer works here" % person["name"])
    shifts.require_sound(start, end)
    if conn.execute("SELECT 1 FROM closed_days WHERE date = ?", (day.isoformat(),)).fetchone():
        raise HireError("the shop is closed on %s" % day.isoformat())
    for other in day_of(conn, day):
        if other["staff_id"] == staff_id and shifts.overlap(start, end, other["start"], other["end"]):
            raise HireError("%s already works then" % person["name"])
    new = conn.execute("INSERT INTO shifts (staff_id, date, start, end) VALUES (?, ?, ?, ?)",
                       (staff_id, day.isoformat(), start, end)).lastrowid
    audit.record(conn, "shift", new, "plan", staff=staff_id, date=day.isoformat())
    return new


def cancel(conn, shift_id):
    row = conn.execute("SELECT * FROM shifts WHERE id = ? AND cancelled = 0", (shift_id,)).fetchone()
    if row is None:
        raise HireError("no shift %s" % shift_id)
    conn.execute("UPDATE shifts SET cancelled = 1 WHERE id = ?", (shift_id,))
    audit.record(conn, "shift", shift_id, "cancel", cancelled=1)


def day_of(conn, day):
    return conn.execute("SELECT s.*, p.name AS name, p.role AS role FROM shifts s JOIN staff p ON p.id = s.staff_id "
                        "WHERE s.date = ? AND s.cancelled = 0 ORDER BY s.start, p.name", (day.isoformat(),)).fetchall()


def minutes_between(conn, staff_id, first, last):
    rows = conn.execute("SELECT start, end FROM shifts WHERE staff_id = ? AND cancelled = 0 AND date BETWEEN ? AND ?",
                        (staff_id, first.isoformat(), last.isoformat()))
    return sum(shifts.paid_minutes(row["start"], row["end"]) for row in rows)
