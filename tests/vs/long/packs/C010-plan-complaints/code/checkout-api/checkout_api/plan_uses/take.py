"""A delivery of a member: free on the plan, or with the delivery fee."""
import datetime as dt
import logging

log = logging.getLogger("uses")
BLOCK = 30  # days


def block_of(since, day):
    """The first day of the thirty days of a plan that a day falls in."""
    first, on = dt.date.fromisoformat(since), dt.date.fromisoformat(day)
    return (first + dt.timedelta(days=(on - first).days // BLOCK * BLOCK)).isoformat()


def take(conn, desk, drop, allowance, fee_cents):
    """drop: {drop, order, member, day, at}. desk: the store of the plan desk. Returns the kind: "free", "fee", "same" for
    what costs nothing and counts for nothing, or None for somebody without a plan."""
    member = desk.execute("SELECT since, state FROM members WHERE member = ?", (drop["member"],)).fetchone()
    if member is None or member["state"] == "ended":
        log.info("drop not on a plan drop=%s order=%s", drop["drop"], drop["order"])
        return None
    start = block_of(member["since"], drop["day"])
    with conn:
        if conn.execute("SELECT 1 FROM uses WHERE drop_id = ?", (drop["drop"],)).fetchone():
            return None
        if conn.execute("SELECT 1 FROM uses WHERE member = ? AND day = ? AND kind != 'same'",
                        (drop["member"], drop["day"])).fetchone():
            kind = "same"
        else:
            used = conn.execute("SELECT COUNT(*) FROM uses WHERE member = ?"
                                " AND kind = 'free' AND day >= ?", (drop["member"], start)).fetchone()[0]
            kind = "free" if member["state"] == "active" and used < allowance else "fee"
        cents = fee_cents if kind == "fee" else 0
        conn.execute("INSERT INTO uses VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            drop["drop"], drop["order"], drop["member"], drop["day"], kind, cents, "open" if cents else "none", drop["at"]))
    log.info("drop taken drop=%s order=%s member=%s kind=%s cents=%d", drop["drop"], drop["order"], drop["member"], kind,
             cents)
    return kind
