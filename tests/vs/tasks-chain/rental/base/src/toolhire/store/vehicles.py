"""The shop's vans and trailers: kilometres driven, fuel, and when they have to be seen to."""
import sqlite3

from toolhire.errors import HireError
from toolhire.rules import checks, dates, money
from toolhire.store import audit


def add(conn, plate, name, inspection_due=None):
    plate = checks.name(plate, "a vehicle: its plate").upper()
    name = checks.name(name, "a vehicle")
    due = inspection_due.isoformat() if inspection_due else None
    try:
        new = conn.execute("INSERT INTO vehicles (plate, name, inspection_due) VALUES (?, ?, ?)",
                           (plate, name, due)).lastrowid
    except sqlite3.IntegrityError:
        raise HireError("there is already a vehicle %s" % plate)
    audit.record(conn, "vehicle", new, "create", plate=plate)
    return new


def get(conn, plate):
    row = conn.execute("SELECT * FROM vehicles WHERE plate = ?", (plate.upper(),)).fetchone()
    if row is None:
        raise HireError("no vehicle %s" % plate)
    return row


def listing(conn):
    return conn.execute("SELECT * FROM vehicles WHERE sold = 0 ORDER BY plate").fetchall()


def odometer(conn, vehicle_id):
    return conn.execute("SELECT COALESCE(MAX(odometer), 0) FROM vehicle_trips WHERE vehicle_id = ?",
                        (vehicle_id,)).fetchone()[0]


def trip(conn, plate, day, reading, purpose):
    """The reading of the odometer at the end of a trip. It only goes up."""
    vehicle = get(conn, plate)
    purpose = checks.name(purpose, "a trip: its purpose")
    last = odometer(conn, vehicle["id"])
    if reading <= last:
        raise HireError("the odometer of %s stood at %d already" % (vehicle["plate"], last))
    conn.execute("INSERT INTO vehicle_trips (vehicle_id, date, odometer, purpose) VALUES (?, ?, ?, ?)",
                 (vehicle["id"], day.isoformat(), reading, purpose))
    audit.record(conn, "vehicle", vehicle["id"], "trip", odometer=reading)
    return reading - last if last else 0


def fuel(conn, plate, day, decilitres, cents):
    vehicle = get(conn, plate)
    checks.positive(decilitres, "the amount of fuel")
    checks.positive(cents, "what it cost")
    conn.execute("INSERT INTO vehicle_fuel (vehicle_id, date, decilitres, cents) VALUES (?, ?, ?, ?)",
                 (vehicle["id"], day.isoformat(), decilitres, cents))
    audit.record(conn, "vehicle", vehicle["id"], "fuel", decilitres=decilitres, cost=cents)


def sell(conn, plate):
    vehicle = get(conn, plate)
    conn.execute("UPDATE vehicles SET sold = 1 WHERE id = ?", (vehicle["id"],))
    audit.record(conn, "vehicle", vehicle["id"], "sell", sold=1)


def year_figures(conn, vehicle_id, year):
    """(kilometres, litres in tenths, cents) of one calendar year."""
    first, last = "%04d-01-01" % year, "%04d-12-31" % year
    before = conn.execute("SELECT COALESCE(MAX(odometer), 0) FROM vehicle_trips WHERE vehicle_id = ? AND date < ?",
                          (vehicle_id, first)).fetchone()[0]
    low, high = conn.execute("SELECT MIN(odometer), MAX(odometer) FROM vehicle_trips WHERE vehicle_id = ? "
                             "AND date BETWEEN ? AND ?", (vehicle_id, first, last)).fetchone()
    kilometres = 0 if high is None else high - (before or low)
    litres, cents = conn.execute("SELECT COALESCE(SUM(decilitres), 0), COALESCE(SUM(cents), 0) FROM vehicle_fuel "
                                 "WHERE vehicle_id = ? AND date BETWEEN ? AND ?", (vehicle_id, first, last)).fetchone()
    return kilometres, litres, cents


def due(conn, today, within=30):
    limit = dates.add_days(today, within).isoformat()
    return [row for row in listing(conn) if row["inspection_due"] and row["inspection_due"] <= limit]


def summary(conn, vehicle_id, year):
    kilometres, litres, cents = year_figures(conn, vehicle_id, year)
    return "%d km, %d.%d l, %s fuel" % (kilometres, litres // 10, litres % 10, money.show(cents))
