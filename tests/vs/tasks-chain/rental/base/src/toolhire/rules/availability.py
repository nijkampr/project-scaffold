"""Whether a tool can go out. Every command that hands a tool out asks here."""
from toolhire.errors import HireError


def open_rental(conn, tool_id):
    return conn.execute("SELECT * FROM rentals WHERE tool_id = ? AND return_date IS NULL", (tool_id,)).fetchone()


def require_free(conn, tool):
    if tool["retired"]:
        raise HireError("tool %s is retired" % tool["code"])
    if open_rental(conn, tool["id"]) is not None:
        raise HireError("tool %s is out" % tool["code"])
