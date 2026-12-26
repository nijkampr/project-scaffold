"""The run of the evening: money back for every refusal that has none yet."""
import logging

from settlement_worker.subst_credits import store

log = logging.getLogger("credits")


def run(conn, day):
    """Returns the ids of the credits it made."""
    made = []
    rows = conn.execute(
        "SELECT r.msg, r.packs, p.id AS pick, p.order_no, p.short, p.cents_each, p.sub_packs, SUM(d.cents) AS difference "
        "FROM refusals r JOIN picks p USING (order_no, line) JOIN differences d ON d.pick = p.id "
        "WHERE r.msg NOT IN (SELECT msg FROM credits) GROUP BY r.msg ORDER BY r.at, r.msg").fetchall()
    with conn:
        for row in rows:
            paid = row["short"] * row["cents_each"] + row["difference"]  # for all the packs that went in
            cents = paid * row["packs"] // row["sub_packs"]
            if cents <= 0:
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO credits VALUES (?, ?, ?, ?, ?, 'open', ?, NULL, NULL)",
                         (ident, row["msg"], row["pick"], row["order_no"], cents, day))
            log.info("credit made credit=%s msg=%s pick=%s order=%s cents=%d", ident, row["msg"], row["pick"],
                     row["order_no"], cents)
            made.append(ident)
    return made
