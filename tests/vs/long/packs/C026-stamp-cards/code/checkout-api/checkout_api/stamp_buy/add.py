"""The nightly run: the stamps of what customers paid go on their cards."""
import logging

from checkout_api.stamp_buy import cards

log = logging.getLogger("add")


def run(conn, day, settings):
    """Handles the asks of before day. An ask is gone once it is handled. Returns the ids of the buys."""
    made = []
    rows = conn.execute("SELECT * FROM asks WHERE day < ? ORDER BY id", (day,)).fetchall()
    with conn:
        for row in rows:
            if row["unit"] == "stamps":
                stamps = row["amount"]
            elif row["amount"] % settings["stamp_cents"]:
                raise ValueError("not a whole number of stamps: %s" % row["id"])
            else:
                stamps = row["amount"] // settings["stamp_cents"]
            ident = "SB-" + row["id"][3:]
            conn.execute("INSERT INTO buys (id, order_no, account, shop, stamps, day, made_on) VALUES (?, ?, ?, ?, ?, ?, ?)",
                         (ident, row["order_no"], row["account"], row["shop"], stamps, row["day"], day))
            cards.put(conn, row["account"], ident, stamps, day, settings["card_stamps"])
            conn.execute("DELETE FROM asks WHERE id = ?", (row["id"],))
            log.info("stamps added buy=%s ask=%s order=%s account=%s amount=%d unit=%s via=%s stamps=%d", ident, row["id"],
                     row["order_no"], row["account"], row["amount"], row["unit"], row["via"], stamps)
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
