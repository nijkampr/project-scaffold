"""The night run: the money back for what was handed back."""
import logging

from settlement_worker.standin_credits import store

log = logging.getLogger("run")


def run(conn, day):
    """Makes the credits of the scans up to day. Returns their ids."""
    rows = conn.execute("SELECT r.msg, r.pick, r.packs, d.cents, d.sub_qty FROM refusals r JOIN debited d USING (pick) "
                        "WHERE r.day <= ? "
                        "AND r.reason != 'damaged' AND r.msg NOT IN (SELECT refusal FROM credits) "
                        "AND r.pick NOT IN (SELECT pick FROM by_hand) ORDER BY r.msg", (day,)).fetchall()
    made = []
    with conn:
        for row in rows:
            ident, cents = store.next_id(conn), row["cents"] * row["packs"] // row["sub_qty"]
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, 'open', NULL)", (ident, row["msg"], row["pick"], cents, day))
            log.info("credit made credit=%s refusal=%s pick=%s cents=%d", ident, row["msg"], row["pick"], cents)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
