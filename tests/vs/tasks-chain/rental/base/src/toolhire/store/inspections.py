"""The inspections done on tools. They inform the counter; they do not stop a rental."""
from toolhire.errors import HireError
from toolhire.rules import checks, dates, inspection
from toolhire.store import audit, tools


def record(conn, code, day, inspector, result, months=12, note=""):
    tool = tools.get(conn, code)
    inspector = checks.name(inspector, "an inspector")
    checks.one_of(result, inspection.RESULTS, "the result")
    until = inspection.valid_until(day, months).isoformat() if result == "passed" else None
    if result == "failed" and not note.strip():
        raise HireError("say in a note why it failed")
    new = conn.execute("INSERT INTO inspections (tool_id, date, inspector, result, valid_until, note) "
                       "VALUES (?, ?, ?, ?, ?, ?)", (tool["id"], day.isoformat(), inspector, result, until, note)).lastrowid
    audit.record(conn, "inspection", new, "record", tool=code, result=result)
    return new


def history(conn, code):
    tool = tools.get(conn, code)
    return conn.execute("SELECT * FROM inspections WHERE tool_id = ? ORDER BY date, id", (tool["id"],)).fetchall()


def latest(conn, tool_id):
    return conn.execute("SELECT * FROM inspections WHERE tool_id = ? ORDER BY date DESC, id DESC LIMIT 1",
                        (tool_id,)).fetchone()


def overview(conn, today, warn_days=30):
    """(tool, standing, valid until) of every tool in use."""
    found = []
    for tool in tools.listing(conn):
        last = latest(conn, tool["id"])
        until = dates.parse(last["valid_until"]) if last is not None and last["valid_until"] else None
        state = inspection.standing(until, today, warn_days)
        if last is not None and last["result"] == "failed":
            state = "failed"
        found.append((tool, state, until))
    return found
