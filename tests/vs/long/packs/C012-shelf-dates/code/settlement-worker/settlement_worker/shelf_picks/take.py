"""A scan of the picking scanners: which packs of which lot went into which parcel."""
import logging

from settlement_worker.shelf_picks import store

log = logging.getLogger("take")


def take(conn, message):
    """Writes one scan. message: {msg, line, parcel, lot, packs, bb, at}, bb being the date on the pack."""
    with conn:
        ident = store.next_id(conn)
        conn.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            ident, message["msg"], message["line"], message["parcel"], message["lot"], message["packs"], message["bb"],
            message["at"]))
    log.info("scan taken msg=%s line=%s parcel=%s lot=%s packs=%d bb=%s", message["msg"], message["line"],
             message["parcel"], message["lot"], message["packs"], message.get("bb") or "-")
    return ident
