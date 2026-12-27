"""Takes one message of a handheld. A message that comes again has the same msg and is taken once."""
import logging

log = logging.getLogger("intake")


def take(conn, message):
    """message: {"msg", "kind", "picker", "at", ...}. kind "badge" has "gate", "scan" has "order", "line" and "pieces",
    "close" has "order"."""
    kind = message["kind"]
    if kind == "badge":
        badge(conn, message)
    elif kind == "scan":
        scan(conn, message)
    elif kind == "close":
        close(conn, message)


def shift_of(conn, picker, day):
    return conn.execute("SELECT * FROM shifts WHERE picker = ? AND day = ?", (picker, day)).fetchone()


def badge(conn, message):
    """A picker has one shift a day, and it starts with the badge at the gate of his zone."""
    day = message["at"][:10]
    made = conn.execute("INSERT OR IGNORE INTO shifts (id, picker, day, zone, at) VALUES (?, ?, ?, ?, ?)",
                        ("SH-" + message["msg"], message["picker"], day, message["gate"], message["at"])).rowcount
    shift = shift_of(conn, message["picker"], day)
    if made:
        log.info("shift started msg=%s picker=%s zone=%s shift=%s", message["msg"], message["picker"], message["gate"],
                 shift["id"])
    else:
        log.info("badge seen msg=%s picker=%s gate=%s shift=%s kept=%s", message["msg"], message["picker"], message["gate"],
                 shift["id"], shift["zone"])


def scan(conn, message):
    """A line that was picked, with the zone it counts in."""
    day = message["at"][:10]
    shift = shift_of(conn, message["picker"], day)
    if shift is None:
        log.warning("scan without a shift msg=%s picker=%s", message["msg"], message["picker"])
        return
    conn.execute("INSERT OR IGNORE INTO picks (msg, picker, day, order_no, line, pieces, zone, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                 (message["msg"], message["picker"], day, message["order"], message["line"], message["pieces"],
                  shift["zone"], message["at"]))
    log.info("scan taken msg=%s picker=%s order=%s line=%d pieces=%d", message["msg"], message["picker"], message["order"],
             message["line"], message["pieces"])


def close(conn, message):
    """The tote of an order is closed and goes to the dock."""
    conn.execute("INSERT OR IGNORE INTO totes (order_no, picker, day, closed_at) VALUES (?, ?, ?, ?)",
                 (message["order"], message["picker"], message["at"][:10], message["at"]))
    log.info("tote closed msg=%s order=%s picker=%s", message["msg"], message["order"], message["picker"])
