"""The nightly run: the points of goods that came back."""
import logging

from settlement_worker.loyal_returns import store

log = logging.getLogger("run")


def take_back(conn, row, day):
    """The points of one return, off the account. Returns the id of the take, None when nothing was given for the order."""
    given = conn.execute("SELECT * FROM given WHERE order_no = ?", (row["order_no"],)).fetchone()
    if given is None:
        return None
    points = given["points"] * row["cents"] // max(given["cents"], 1)
    ident = store.next_id(conn, "takes", "TK")
    conn.execute("INSERT INTO takes VALUES (?, ?, ?, ?, ?, 'run')", (ident, row["id"], given["account"], points, day))
    conn.execute("UPDATE returns SET state = 'done' WHERE id = ?", (row["id"],))
    log.info("points taken back take=%s return=%s account=%s points=%d", ident, row["id"], given["account"], points)
    return ident


def run(conn, day):
    """Returns the ids of the takes."""
    with conn:
        rows = conn.execute("SELECT * FROM returns WHERE state = 'open' AND day < ? ORDER BY id", (day,)).fetchall()
        made = [take_back(conn, row, day) for row in rows]
    return [one for one in made if one]
