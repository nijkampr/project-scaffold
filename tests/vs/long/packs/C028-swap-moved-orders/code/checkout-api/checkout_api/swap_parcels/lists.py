"""The list a hall packs and drives from, and what a change of address does to a parcel."""
import logging
import sqlite3

log = logging.getLogger("swap_parcels")


def follow(conn, orders_path):
    """Gives the parcels that are on no list yet the address of their order."""
    orders = sqlite3.connect(orders_path)
    orders.row_factory = sqlite3.Row
    moved = orders.execute("SELECT order_no, door, hall FROM orders WHERE order_no IN (SELECT order_no FROM moves) "
                           "ORDER BY order_no").fetchall()
    orders.close()
    with conn:
        for order in moved:
            conn.execute("UPDATE parcels SET door = ?, hall = ? WHERE order_no = ? AND state = 'due'",
                         (order["door"], order["hall"], order["order_no"]))


def list_day(conn, day, hall):
    """Puts the parcels of a hall for a day on its list. Returns their ids."""
    rows = conn.execute("SELECT * FROM parcels WHERE day = ? AND hall = ? AND state = 'due' ORDER BY id", (day, hall)).fetchall()
    with conn:
        for row in rows:
            conn.execute("UPDATE parcels SET state = 'listed' WHERE id = ?", (row["id"],))
            log.info("parcel listed parcel=%s order=%s hall=%s door=%s", row["id"], row["order_no"], hall, row["door"])
    return [row["id"] for row in rows]
