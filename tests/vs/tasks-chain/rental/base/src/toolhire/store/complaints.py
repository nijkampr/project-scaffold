"""Complaints: what was said, about which rental, what was done about it."""
from toolhire.errors import HireError
from toolhire.rules import checks, dates
from toolhire.store import audit, rentals, staff

SUBJECTS = ("tool", "price", "service", "delivery", "other")
ANSWER_WITHIN_DAYS = 5


def open_complaint(conn, rental_id, subject, text, day):
    rentals.get(conn, rental_id)
    checks.one_of(subject, SUBJECTS, "the subject")
    text = checks.name(text, "a complaint: its text")
    new = conn.execute("INSERT INTO complaints (rental_id, date, subject, text) VALUES (?, ?, ?, ?)",
                       (rental_id, day.isoformat(), subject, text)).lastrowid
    audit.record(conn, "complaint", new, "open", rental=rental_id, subject=subject)
    return new


def get(conn, complaint_id):
    row = conn.execute("SELECT p.*, c.name AS customer_name FROM complaints p JOIN rentals r ON r.id = p.rental_id "
                       "JOIN customers c ON c.id = r.customer_id WHERE p.id = ?", (complaint_id,)).fetchone()
    if row is None:
        raise HireError("no complaint %s" % complaint_id)
    return row


def note(conn, complaint_id, staff_id, text, day):
    """What somebody did or said about it, in the order it happened."""
    complaint = get(conn, complaint_id)
    if complaint["closed"] is not None:
        raise HireError("complaint %s is closed" % complaint_id)
    person = staff.get(conn, staff_id)
    text = checks.name(text, "a note: its text")
    if day.isoformat() < complaint["date"]:
        raise HireError("a note cannot be older than its complaint")
    conn.execute("INSERT INTO complaint_notes (complaint_id, staff_id, date, text) VALUES (?, ?, ?, ?)",
                 (complaint_id, person["id"], day.isoformat(), text))
    audit.record(conn, "complaint", complaint_id, "note", staff=person["id"])


def close(conn, complaint_id, day):
    complaint = get(conn, complaint_id)
    if complaint["closed"] is not None:
        raise HireError("complaint %s is closed already" % complaint_id)
    if not notes(conn, complaint_id):
        raise HireError("write down what was done before closing complaint %s" % complaint_id)
    conn.execute("UPDATE complaints SET closed = ? WHERE id = ?", (day.isoformat(), complaint_id))
    audit.record(conn, "complaint", complaint_id, "close", date=day.isoformat())


def notes(conn, complaint_id):
    return conn.execute("SELECT n.*, p.name AS name FROM complaint_notes n JOIN staff p ON p.id = n.staff_id "
                        "WHERE n.complaint_id = ? ORDER BY n.date, n.id", (complaint_id,)).fetchall()


def waiting(conn, today):
    """Open complaints with no note yet that are older than the time the shop gives itself."""
    limit = dates.add_days(today, -ANSWER_WITHIN_DAYS).isoformat()
    rows = conn.execute("SELECT id FROM complaints p WHERE closed IS NULL AND date < ? AND NOT EXISTS "
                        "(SELECT 1 FROM complaint_notes n WHERE n.complaint_id = p.id) ORDER BY date, id", (limit,))
    return [get(conn, row["id"]) for row in rows.fetchall()]


def listing(conn, include_closed=False):
    sql = "SELECT id FROM complaints %s ORDER BY date, id" % ("" if include_closed else "WHERE closed IS NULL")
    return [get(conn, row["id"]) for row in conn.execute(sql).fetchall()]
