"""The nightly run: who pays for what came back broken."""
import logging

from settlement_worker.takeback_claims import store

log = logging.getLogger("run")


def party(conn, item):
    """(who is charged, its name), or None when it is our own loss."""
    if item["reason"] == "damaged" and item["day"] == item["delivered"]:
        return "carrier", item["carrier"]
    if item["reason"] == "faulty":
        return "supplier", conn.execute("SELECT supplier FROM costs WHERE sku = ?", (item["sku"],)).fetchone()[0]
    return None


def run(conn, day):
    """Returns the ids of the claims made."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM handbacks WHERE state = 'taken' AND at < ? AND id NOT IN "
                            "(SELECT handback FROM claims) ORDER BY at, id", (day,)).fetchall()
        for item in rows:
            found = party(conn, item)
            if found is None:
                continue
            each = conn.execute("SELECT cents FROM costs WHERE sku = ?", (item["sku"],)).fetchone()[0]
            ident = store.next_id(conn, "claims", "CL")
            conn.execute("INSERT INTO claims VALUES (?, ?, ?, ?, ?, 'open', ?, NULL)", (
                ident, item["id"], found[0], found[1], each * item["qty"], day))
            log.info("claim made claim=%s handback=%s party=%s name=%s cents=%d", ident, item["id"], found[0], found[1],
                     each * item["qty"])
            made.append(ident)
    log.info("run finished made=%d", len(made))
    return made
