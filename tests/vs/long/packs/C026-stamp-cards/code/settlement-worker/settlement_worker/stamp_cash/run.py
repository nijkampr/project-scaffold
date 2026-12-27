"""The nightly run: money for the cards that customers asked to have paid out."""
import logging

log = logging.getLogger("run")


def run(conn, day, card_cents, card_stamps):
    """Handles the open requests of before day. Returns the ids of the payments."""
    made = []
    rows = conn.execute("SELECT * FROM requests WHERE state = 'open' AND asked_on < ? ORDER BY id", (day,)).fetchall()
    with conn:
        for row in rows:
            card = conn.execute("SELECT * FROM cards WHERE id = ?", (row["card"],)).fetchone()
            if card is None or card["stamps"] < card_stamps:
                reason = "not_full"
            elif conn.execute("SELECT 1 FROM used WHERE card = ?", (row["card"],)).fetchone():
                reason = "used"
            elif conn.execute("SELECT 1 FROM payments WHERE card = ? AND state != 'withdrawn'", (row["card"],)).fetchone():
                reason = "paid_before"
            else:
                reason = None
            if reason:
                conn.execute("UPDATE requests SET state = 'refused' WHERE id = ?", (row["id"],))
                log.info("request refused request=%s card=%s reason=%s", row["id"], row["card"], reason)
                continue
            ident = "SM-" + row["id"][3:]
            conn.execute("INSERT INTO payments VALUES (?, ?, ?, ?, ?, 'open', NULL)",
                         (ident, row["id"], row["card"], card_cents, day))
            conn.execute("UPDATE requests SET state = 'paid' WHERE id = ?", (row["id"],))
            log.info("payment made payment=%s request=%s card=%s cents=%d", ident, row["id"], row["card"], card_cents)
            made.append(ident)
    log.info("run finished requests=%d made=%d", len(rows), len(made))
    return made
