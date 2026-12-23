"""The yearly count of the tools: every tool on the premises is scanned, and what is missing shows."""
from toolhire.errors import HireError
from toolhire.rules import checks
from toolhire.store import audit, tools


def current(conn):
    return conn.execute("SELECT * FROM stocktakes WHERE finished IS NULL").fetchone()


def require_current(conn):
    row = current(conn)
    if row is None:
        raise HireError("no stocktake is running")
    return row


def start(conn, day, by):
    if current(conn) is not None:
        raise HireError("a stocktake is already running")
    by = checks.name(by, "whoever counts")
    new = conn.execute("INSERT INTO stocktakes (started, counted_by) VALUES (?, ?)", (day.isoformat(), by)).lastrowid
    audit.record(conn, "stocktake", new, "start", date=day.isoformat())
    return new


def scan(conn, code, place=""):
    take = require_current(conn)
    tool = tools.get(conn, code)
    if conn.execute("SELECT 1 FROM stocktake_scans WHERE stocktake_id = ? AND tool_id = ?",
                    (take["id"], tool["id"])).fetchone():
        raise HireError("tool %s was scanned already" % code)
    conn.execute("INSERT INTO stocktake_scans (stocktake_id, tool_id, place) VALUES (?, ?, ?)",
                 (take["id"], tool["id"], place))
    audit.record(conn, "stocktake", take["id"], "scan", tool=code)


def outcome(conn, stocktake_id):
    """(missing, unexpected): tools that should be in the shop and were not scanned, and scans of tools that should not."""
    scanned = {row["tool_id"] for row in conn.execute("SELECT tool_id FROM stocktake_scans WHERE stocktake_id = ?",
                                                      (stocktake_id,))}
    out = {row["tool_id"] for row in conn.execute("SELECT tool_id FROM rentals WHERE return_date IS NULL")}
    in_use = tools.listing(conn)
    missing = [tool for tool in in_use if tool["id"] not in scanned and tool["id"] not in out]
    unexpected = [tool for tool in in_use if tool["id"] in scanned and tool["id"] in out]
    return missing, unexpected


def finish(conn, day):
    take = require_current(conn)
    if day.isoformat() < take["started"]:
        raise HireError("a stocktake cannot end before it started")
    conn.execute("UPDATE stocktakes SET finished = ? WHERE id = ?", (day.isoformat(), take["id"]))
    audit.record(conn, "stocktake", take["id"], "finish", date=day.isoformat())
    return outcome(conn, take["id"])


def listing(conn):
    return conn.execute("SELECT s.*, (SELECT COUNT(*) FROM stocktake_scans c WHERE c.stocktake_id = s.id) AS scans "
                        "FROM stocktakes s ORDER BY s.id").fetchall()
