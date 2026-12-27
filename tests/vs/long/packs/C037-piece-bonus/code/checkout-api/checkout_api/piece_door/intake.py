"""Takes what a driver reports at the door: {"msg", "order", "line", "kind", "pieces", "at"}, kind "wrong" or "missing"."""
import logging

log = logging.getLogger("intake")


def picker_of(conn, order_no, line):
    """Who the mistake is charged to: every order has its picker, the one on the tote."""
    tote = conn.execute("SELECT picker FROM totes WHERE order_no = ?", (order_no,)).fetchone()
    return tote["picker"] if tote else None


def take(conn, message):
    tote = conn.execute("SELECT day FROM totes WHERE order_no = ?", (message["order"],)).fetchone()
    picker = picker_of(conn, message["order"], message["line"])
    if tote is None or picker is None:
        log.warning("order not known msg=%s order=%s", message["msg"], message["order"])
        return
    conn.execute("INSERT OR IGNORE INTO errors (id, order_no, line, kind, pieces, day, picker, reported_at) "
                 "VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (message["msg"], message["order"], message["line"], message["kind"],
                                                     message["pieces"], tote["day"], picker, message["at"]))
    log.info("door report taken error=%s order=%s line=%d kind=%s pieces=%d charged=%s", message["msg"], message["order"],
             message["line"], message["kind"], message["pieces"], picker)
