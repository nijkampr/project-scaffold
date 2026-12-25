"""The message that a delivery reached the door."""
import logging

from checkout_api.loyal_earn import rules, store

log = logging.getLogger("give")


def take(conn, message, settings):
    """message: order, part, account ("" for a guest), shop, cents, pointed_cents and at. Returns the id of the grant, None
    when the message gives nothing."""
    day = message["at"][:10]
    log.info("delivery taken order=%s part=%d account=%s shop=%s cents=%d pointed=%d", message["order"], message["part"],
             message["account"] or "-", message["shop"], message["cents"], message["pointed_cents"])
    with conn:
        delivery = store.next_id(conn, "deliveries", "DL")
        conn.execute("INSERT INTO deliveries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            delivery, message["order"], message["part"], message["account"], message["shop"], message["cents"],
            message["pointed_cents"], day, message["at"]))
        if not message["account"]:
            return None
        base = rules.base(message["pointed_cents"], settings)
        points = base
        ident = store.next_id(conn, "grants", "GR")
        conn.execute("INSERT INTO grants VALUES (?, ?, ?, ?, ?, ?, ?, 'earn')",
                     (ident, delivery, message["order"], message["account"], points, base, day))
    log.info("points given grant=%s order=%s account=%s points=%d base=%d", ident, message["order"], message["account"],
             points, base)
    return ident
