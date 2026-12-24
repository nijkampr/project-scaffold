"""Monday's transfer: the open payouts and the corrections that have not gone out yet."""
import logging

log = logging.getLogger("send")


def correct(conn, payout, parcels, amount_cents, reason):
    """Adds a correction to a payout that was sent. parcels is 0 when it is about money only. Returns its id."""
    row = conn.execute("SELECT state FROM payouts WHERE id = ?", (payout,)).fetchone()
    if row is None or row["state"] != "sent":
        raise ValueError("no sent payout %s" % payout)
    number = conn.execute("SELECT COUNT(*) FROM corrections WHERE payout = ?", (payout,)).fetchone()[0] + 1
    ident = "CC-%s-%d" % (payout[3:], number)
    with conn:
        conn.execute("INSERT INTO corrections VALUES (?, ?, ?, ?, ?, NULL)", (ident, payout, parcels, amount_cents, reason))
    return ident


def send(conn, day):
    """Marks what is open as sent on that day. Returns {depot: cents} of the transfer."""
    totals = {}
    with conn:
        for row in conn.execute("SELECT id, depot, amount_cents FROM payouts WHERE state = 'open' AND day < ?",
                                (day,)).fetchall():
            totals[row["depot"]] = totals.get(row["depot"], 0) + row["amount_cents"]
            conn.execute("UPDATE payouts SET state = 'sent', sent_on = ? WHERE id = ?", (day, row["id"]))
        for row in conn.execute("SELECT c.id, p.depot, c.amount_cents FROM corrections c JOIN payouts p ON p.id = c.payout "
                                "WHERE c.sent_on IS NULL").fetchall():
            totals[row["depot"]] = totals.get(row["depot"], 0) + row["amount_cents"]
            conn.execute("UPDATE corrections SET sent_on = ? WHERE id = ?", (day, row["id"]))
    for depot, cents in sorted(totals.items()):
        log.info("transfer sent depot=%s amount=%d", depot, cents)
    return totals
