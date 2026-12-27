"""Changes of address: what comes in, and what the orders say after it."""
import datetime as dt
import logging

from checkout_api.swap_moves import store

log = logging.getLogger("swap_moves")


def receive(conn, message):
    """A change as the app sends it: msg, order, door, asked_at and got_at."""
    with conn:
        conn.execute("INSERT OR IGNORE INTO inbox (msg, order_no, door, asked_at, got_at) VALUES (?, ?, ?, ?, ?)",
                     (message["msg"], message["order"], message["door"], message["asked_at"], message["got_at"]))
    log.info("change received msg=%s order=%s door=%s asked=%s", message["msg"], message["order"], message["door"],
             message["asked_at"])


def area_of(conn, door, day):
    """(zone, hall) of a door: the row of the most of its postcode."""
    postcode = door.split("-")[0]
    rows = {row["prefix"]: row for row in conn.execute("SELECT * FROM areas")}
    for size in range(len(postcode), 3, -1):
        if postcode[:size] in rows:
            return rows[postcode[:size]]["zone"], rows[postcode[:size]]["hall"]
    raise LookupError("no area for " + postcode)


def too_late(order, got_at, times):
    """Whether the hall of the order had made its list. times: {hall: "HH:MM"}."""
    eve = dt.date.fromisoformat(order["day"]) - dt.timedelta(days=1)
    return got_at >= "%sT%s:00Z" % (eve.isoformat(), times[order["hall"]])


def apply(conn, at, times):
    """Applies the changes that came in up to at. Returns the ids of the moves."""
    made = []
    rows = conn.execute("SELECT * FROM inbox WHERE got_at <= ? AND msg NOT IN (SELECT msg FROM moves) "
                        "ORDER BY got_at, msg",
                        (at,)).fetchall()
    with conn:
        for row in rows:
            order = conn.execute("SELECT * FROM orders WHERE order_no = ?", (row["order_no"],)).fetchone()
            last = conn.execute("SELECT MAX(asked_at) FROM moves WHERE order_no = ? AND state = 'done'",
                                (row["order_no"],)).fetchone()[0]
            zone, hall = area_of(conn, row["door"], row["got_at"][:10])
            state = "late" if too_late(order, row["got_at"], times) else "old" if last and row["asked_at"] < last else "done"
            ident = store.next_id(conn)
            conn.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                         (ident, row["msg"], row["order_no"], order["door"], row["door"], zone, hall, state, row["asked_at"], at))
            if state == "done":
                conn.execute("UPDATE orders SET door = ?, zone = ?, hall = ? WHERE order_no = ?",
                             (row["door"], zone, hall, row["order_no"]))
            log.info("change applied move=%s msg=%s order=%s door=%s zone=%s hall=%s state=%s", ident, row["msg"], row["order_no"],
                     row["door"], zone, hall, state)
            made.append(ident)
    return made
