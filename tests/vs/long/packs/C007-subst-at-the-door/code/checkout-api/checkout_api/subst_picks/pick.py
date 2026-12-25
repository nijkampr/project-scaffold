"""The choices of the customers, and the lines the pickers could not fill."""
import logging

from checkout_api.subst_picks import store

log = logging.getLogger("pick")
DEFAULT = "capped"  # what an order without a choice gets


def choose(conn, order_no, rule, at):
    """What a customer said about replacing what we do not have. rule: any, capped or none."""
    ident = store.next_id(conn, "choices", "CH")
    with conn:
        conn.execute("INSERT INTO choices VALUES (?, ?, ?, ?)", (ident, order_no, rule, at))
    log.info("choice taken choice=%s order=%s rule=%s", ident, order_no, rule)
    return ident


def rule_of(conn, order_no):
    """What the customer said about this order."""
    row = conn.execute("SELECT rule FROM choices WHERE order_no = ? ORDER BY at DESC, id DESC LIMIT 1", (order_no,)).fetchone()
    return row["rule"] if row else DEFAULT


def take(conn, message):
    """A line a picker could not fill, with what he wants to put in its place. message: msg, order_no, line, hall, article,
    supplier, packs, short, cents_each, sub_article, sub_packs, sub_cents_each and at. Returns the id of the pick, None for
    a message that was taken before."""
    if conn.execute("SELECT 1 FROM picks WHERE msg = ?", (message["msg"],)).fetchone():
        return None
    rule = rule_of(conn, message["order_no"])
    left_out = rule == "none" or not message["sub_packs"]
    ident = store.next_id(conn, "picks", "PK")
    with conn:
        conn.execute("INSERT INTO picks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            ident, message["msg"], message["order_no"], message["line"], message["hall"], message["article"],
            message["supplier"], message["packs"], message["short"], message["cents_each"],
            None if left_out else message["sub_article"], 0 if left_out else message["sub_packs"],
            0 if left_out else message["sub_cents_each"], rule, message["at"]))
    log.info("line taken pick=%s msg=%s order=%s line=%d hall=%s short=%d sub=%s sub_packs=%d rule=%s taken_at=%s", ident,
             message["msg"], message["order_no"], message["line"], message["hall"], message["short"],
             "-" if left_out else message["sub_article"], 0 if left_out else message["sub_packs"], rule, message["at"])
    return ident
