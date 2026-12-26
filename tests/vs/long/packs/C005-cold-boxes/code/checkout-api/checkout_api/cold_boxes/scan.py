"""The scans at the hall."""
import logging

log = logging.getLogger("scan")


def out(conn, ident, box, order_no, at):
    with conn:
        conn.execute("INSERT OR IGNORE INTO scans VALUES (?, ?, 'out', ?, ?)", (ident, box, order_no, at))
    log.info("box out scan=%s box=%s order=%s", ident, box, order_no)


def back(conn, ident, box, at):
    """A box that comes back is scanned without its order: it is the one it last left with."""
    row = conn.execute("SELECT order_no FROM scans WHERE box = ? AND kind = 'out' ORDER BY at DESC LIMIT 1", (box,)).fetchone()
    order_no = row["order_no"] if row else None
    with conn:
        conn.execute("INSERT OR IGNORE INTO scans VALUES (?, ?, 'back', ?, ?)", (ident, box, order_no, at))
    log.info("box back scan=%s box=%s order=%s", ident, box, order_no)
    return order_no
