"""What the people of quality decide by hand."""
import logging

log = logging.getLogger("quality")


def release(conn, order_no, who, day):
    """The goods were probed and are fine. True when there was a hold to release."""
    with conn:
        done = conn.execute("UPDATE holds SET state = 'released', released_by = ?, released_on = ? "
                            "WHERE order_no = ? AND state = 'held'", (who, day, order_no))
    if done.rowcount:
        log.info("hold released order=%s by=%s", order_no, who.replace(" ", "_"))
    return bool(done.rowcount)


def hold(conn, order_no, who):
    """A hold by hand, for goods that are bad for another reason. It has no minutes and no time."""
    row = conn.execute("SELECT * FROM packings WHERE order_no = ?", (order_no,)).fetchone()
    if row is None:
        return False
    with conn:
        done = conn.execute("INSERT OR IGNORE INTO holds (order_no, box, day, minutes, made_by) VALUES (?, ?, ?, 0, ?)",
                            (order_no, row["box"], row["day"], who))
    if done.rowcount:
        log.info("hold made by hand order=%s by=%s", order_no, who.replace(" ", "_"))
    return bool(done.rowcount)
