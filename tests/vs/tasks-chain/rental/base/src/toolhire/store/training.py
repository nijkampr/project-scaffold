"""What the staff are trained for, and until when. A forklift or a chain saw is only shown by somebody who is."""
from toolhire.errors import HireError
from toolhire.rules import dates
from toolhire.store import audit, staff, tools


def record(conn, staff_id, group_name, day, until=None):
    person = staff.get(conn, staff_id)
    group_id = tools.group(conn, group_name)["id"]
    if until is not None and until < day:
        raise HireError("a certificate cannot end before it starts")
    new = conn.execute("INSERT INTO trainings (staff_id, group_id, date, until) VALUES (?, ?, ?, ?)",
                       (person["id"], group_id, day.isoformat(), until.isoformat() if until else None)).lastrowid
    audit.record(conn, "training", new, "record", staff=person["id"], group=group_id)
    return new


def who_can(conn, group_name, day):
    """The people who are trained for a group on that day."""
    group_id = tools.group(conn, group_name)["id"]
    return conn.execute("SELECT DISTINCT p.* FROM trainings t JOIN staff p ON p.id = t.staff_id "
                        "WHERE t.group_id = ? AND p.active = 1 AND t.date <= ? "
                        "AND (t.until IS NULL OR t.until >= ?) ORDER BY p.name",
                        (group_id, day.isoformat(), day.isoformat())).fetchall()


def running_out(conn, today, within=60):
    limit = dates.add_days(today, within).isoformat()
    return conn.execute("SELECT p.name, g.name AS group_name, MAX(t.until) AS until FROM trainings t "
                        "JOIN staff p ON p.id = t.staff_id JOIN tool_groups g ON g.id = t.group_id "
                        "WHERE p.active = 1 AND t.until IS NOT NULL GROUP BY t.staff_id, t.group_id "
                        "HAVING MAX(t.until) <= ? ORDER BY until, p.name", (limit,)).fetchall()

