"""The nightly run: a full card goes on an order that asked for it."""
import logging

log = logging.getLogger("apply")


def run(conn, day, card_cents):
    """Handles the wants of before day. A want is gone once it is handled. Returns the ids of the payouts."""
    made = []
    rows = conn.execute("SELECT * FROM wants WHERE day < ? ORDER BY id", (day,)).fetchall()
    with conn:
        for row in rows:
            card = conn.execute("SELECT * FROM full_cards WHERE account = ? AND state = 'ready' AND full_on < ? "
                                "ORDER BY card LIMIT 1", (row["account"], day)).fetchone()
            if card is None:
                log.info("no card ready want=%s account=%s", row["id"], row["account"])
            elif row["total_cents"] < card_cents:
                log.info("order too small for a card want=%s order=%s total=%d", row["id"], row["order_no"], row["total_cents"])
                continue
            else:
                ident = "SP-" + row["id"][3:]
                conn.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, ?, ?)",
                             (ident, card["card"], row["account"], row["order_no"], card_cents, row["day"]))
                conn.execute("UPDATE full_cards SET state = 'used' WHERE card = ?", (card["card"],))
                log.info("card put on order payout=%s card=%s account=%s order=%s total=%d value=%d", ident, card["card"],
                         row["account"], row["order_no"], row["total_cents"], card_cents)
                made.append(ident)
            conn.execute("DELETE FROM wants WHERE id = ?", (row["id"],))
    log.info("run finished made=%d", len(made))
    return made
