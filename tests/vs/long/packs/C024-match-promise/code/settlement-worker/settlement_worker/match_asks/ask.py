"""A customer at the door who has seen it cheaper: the difference is credit at once. A message is {"msg": "AK-1", "order":
"TM1", "article": "GA-1", "day": "2026-01-31"}."""
import logging

from settlement_worker.match_asks import store

log = logging.getLogger("ask")


def take(conn, message, rivals):
    """Settles one ask. Returns the id, or None when there is nothing to give."""
    line = conn.execute("SELECT * FROM lines WHERE order_no = ? AND article = ?",
                        (message["order"], message["article"])).fetchone()
    shown = [conn.execute("SELECT cents FROM offers WHERE rival = ? AND article = ? AND day = ? AND off IS NULL ORDER BY "
                          "list DESC LIMIT 1", (rival, message["article"], message["day"])).fetchone() for rival in rivals]
    shown = [row["cents"] for row in shown if row]
    if line is None or not shown or min(shown) >= line["cents_each"]:
        log.info("ask answered msg=%s order=%s nothing=yes", message["msg"], message["order"])
        return None
    with conn:
        if conn.execute("SELECT 1 FROM asks WHERE order_no = ? AND article = ?",
                        (message["order"], message["article"])).fetchone():
            return None
        ident, cents = store.next_id(conn), line["units"] * (line["cents_each"] - min(shown))
        conn.execute("INSERT INTO asks VALUES (?, ?, ?, ?, ?, ?, ?)", (
            ident, message["msg"], message["order"], message["article"], line["units"], cents, message["day"]))
    log.info("ask paid ask=%s msg=%s order=%s article=%s cents=%d", ident, message["msg"], message["order"],
             message["article"], cents)
    return ident
