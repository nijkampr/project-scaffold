"""The nightly run: the carrier of each new address hears of it."""
import logging
import sqlite3

from settlement_worker.swap_carriers import store

log = logging.getLogger("swap_carriers")


def carrier_of(conn, door, day):
    district = door[:4]
    row = conn.execute("SELECT carrier FROM carriers WHERE prefix = ? AND since <= ?", (district, day)).fetchone()
    return row["carrier"] if row else None


def run(conn, orders_path, day):
    """A notice for every change of the day before. Returns the ids."""
    orders = sqlite3.connect(orders_path)
    orders.row_factory = sqlite3.Row
    moves = orders.execute("SELECT id, order_no, door FROM moves WHERE taken_at >= date(?, '-1 day') AND taken_at < ? "
                           "ORDER BY taken_at, msg", (day, day)).fetchall()
    orders.close()
    made = []
    with conn:
        for move in moves:
            carrier = carrier_of(conn, move["door"], day)
            if carrier is None or conn.execute("SELECT 1 FROM notices WHERE move = ?", (move["id"],)).fetchone():
                continue
            ident = store.next_id(conn)
            conn.execute("INSERT INTO notices VALUES (?, ?, ?, ?, ?)", (ident, move["id"], move["order_no"], carrier, day))
            log.info("carrier told notice=%s move=%s order=%s carrier=%s", ident, move["id"], move["order_no"], carrier)
            made.append(ident)
    return made
