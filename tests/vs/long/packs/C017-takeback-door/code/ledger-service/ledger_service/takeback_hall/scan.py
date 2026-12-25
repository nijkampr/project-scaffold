"""Takes the messages of the scanners, as the gateway brings them."""
import logging

from ledger_service.takeback_hall import store

log = logging.getLogger("scan")


def take(conn, message):
    """message: {msg, scanner, press, order, sku, qty, day, at}. Returns the id of the scan, or None for one that is there
    already."""
    if conn.execute("SELECT 1 FROM scans WHERE order_no = ? AND sku = ? AND day = ?",
                    (message["order"], message["sku"], message["day"])).fetchone():
        log.info("message seen before msg=%s", message["msg"])
        return None
    ident = store.next_id(conn, "scans", "HS")
    conn.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
        ident, message["msg"], message["scanner"], message["order"], message["sku"], message["qty"], message["day"],
        message["at"]))
    log.info("scan taken id=%s msg=%s press=%s scanner=%s order=%s sku=%s qty=%d", ident, message["msg"], message["press"],
             message["scanner"], message["order"], message["sku"], message["qty"])
    return ident
