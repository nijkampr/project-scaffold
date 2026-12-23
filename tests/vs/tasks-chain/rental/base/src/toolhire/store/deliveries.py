"""Bringing tools to a building site and fetching them: runs of one driver on one day, with stops in order."""
from toolhire.errors import HireError
from toolhire.rules import checks
from toolhire.store import audit, rentals, staff

KINDS = ("bring", "fetch")
MOST_STOPS = 12


def plan(conn, day, driver_id):
    driver = staff.get(conn, driver_id)
    if driver["role"] != "driver" or not driver["active"]:
        raise HireError("%s does not drive" % driver["name"])
    if conn.execute("SELECT 1 FROM delivery_runs WHERE date = ? AND driver_id = ?",
                    (day.isoformat(), driver_id)).fetchone():
        raise HireError("%s already has a run on %s" % (driver["name"], day.isoformat()))
    new = conn.execute("INSERT INTO delivery_runs (date, driver_id) VALUES (?, ?)", (day.isoformat(), driver_id)).lastrowid
    audit.record(conn, "run", new, "plan", date=day.isoformat(), driver=driver_id)
    return new


def get(conn, run_id):
    row = conn.execute("SELECT r.*, s.name AS driver_name FROM delivery_runs r JOIN staff s ON s.id = r.driver_id "
                       "WHERE r.id = ?", (run_id,)).fetchone()
    if row is None:
        raise HireError("no run %s" % run_id)
    return row


def stops(conn, run_id):
    return conn.execute("SELECT p.*, t.code AS code, t.name AS tool_name, c.name AS customer_name, c.street AS street, "
                        "c.town AS town, c.phone AS phone FROM delivery_stops p "
                        "JOIN rentals r ON r.id = p.rental_id JOIN tools t ON t.id = r.tool_id "
                        "JOIN customers c ON c.id = r.customer_id WHERE p.run_id = ? ORDER BY p.position",
                        (run_id,)).fetchall()


def add_stop(conn, run_id, rental_id, kind, note=""):
    get(conn, run_id)
    checks.one_of(kind, KINDS, "the kind of stop")
    rental = rentals.get(conn, rental_id)
    if rental["return_date"] is not None:
        raise HireError("rental %s is already back" % rental_id)
    present = stops(conn, run_id)
    if len(present) >= MOST_STOPS:
        raise HireError("a run has at most %d stops" % MOST_STOPS)
    if any(stop["rental_id"] == rental_id and stop["kind"] == kind for stop in present):
        raise HireError("rental %s is on this run already" % rental_id)
    position = max((stop["position"] for stop in present), default=0) + 1
    conn.execute("INSERT INTO delivery_stops (run_id, rental_id, kind, position, note) VALUES (?, ?, ?, ?, ?)",
                 (run_id, rental_id, kind, position, note))
    audit.record(conn, "run", run_id, "stop", rental=rental_id, kind=kind)


def move_first(conn, run_id, rental_id):
    """Drive to this one first; the others keep their order."""
    present = stops(conn, run_id)
    chosen = [stop for stop in present if stop["rental_id"] == rental_id]
    if not chosen:
        raise HireError("rental %s is not on run %s" % (rental_id, run_id))
    order = chosen + [stop for stop in present if stop["rental_id"] != rental_id]
    for position, stop in enumerate(order, 1):
        conn.execute("UPDATE delivery_stops SET position = ? WHERE id = ?", (position, stop["id"]))
    audit.record(conn, "run", run_id, "first", rental=rental_id)


def done(conn, run_id, rental_id):
    get(conn, run_id)
    changed = conn.execute("UPDATE delivery_stops SET done = 1 WHERE run_id = ? AND rental_id = ?",
                           (run_id, rental_id)).rowcount
    if not changed:
        raise HireError("rental %s is not on run %s" % (rental_id, run_id))
    audit.record(conn, "run", run_id, "done", rental=rental_id)


def on_day(conn, day):
    return conn.execute("SELECT r.*, s.name AS driver_name FROM delivery_runs r JOIN staff s ON s.id = r.driver_id "
                        "WHERE r.date = ? ORDER BY s.name", (day.isoformat(),)).fetchall()
