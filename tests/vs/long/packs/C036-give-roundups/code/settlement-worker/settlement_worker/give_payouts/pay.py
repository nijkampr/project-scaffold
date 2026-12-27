"""The run of a night: the payouts of a month that has ended."""
import logging

from settlement_worker.give_payouts import store

log = logging.getLogger("pay")


def run(conn, gifts, day):
    """Makes the payouts of the months that ended before day. gifts: the store of the checkout. Returns the ids."""
    made = []
    done = {row["month"] for row in conn.execute("SELECT month FROM payouts")}
    months = gifts.execute("SELECT * FROM months WHERE last_day < ? ORDER BY first_day", (day,)).fetchall()
    for month in months:
        if month["first_day"] in done:
            continue
        rows = gifts.execute("SELECT * FROM gifts WHERE state = 'ok' AND cents > 0 AND deliver_on BETWEEN ? AND ? "
                             "ORDER BY order_no", (month["first_day"], month["last_day"])).fetchall()
        shares = {}
        for row in rows:
            shares.setdefault(row["charity"], []).append(row)
        with conn:
            for charity in sorted(shares):
                ident = store.next_id(conn, "payouts", "PO")
                taken = conn.execute("SELECT * FROM adjustments WHERE payout IS NULL AND charity = ?", (charity,)).fetchall()
                cents = sum(row["cents"] for row in shares[charity]) + sum(row["cents"] for row in taken)
                conn.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, 'open', ?, NULL)",
                             (ident, month["first_day"], charity, cents, day))
                conn.executemany("INSERT INTO lines VALUES (?, ?, ?)",
                                 [(ident, row["order_no"], row["cents"]) for row in shares[charity]])
                conn.executemany("UPDATE adjustments SET payout = ? WHERE id = ?", [(ident, row["id"]) for row in taken])
                log.info("payout made payout=%s month=%s charity=%s gifts=%d cents=%d", ident, month["first_day"], charity,
                         len(shares[charity]), cents)
                made.append(ident)
    return made
