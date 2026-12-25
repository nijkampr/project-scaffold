"""Charging the deposit when an order leaves the shop."""
import logging

log = logging.getLogger("charge")


def charge(conn, order_no, shop, size, crates, at, rates):
    """rates: {size: cents a crate}. Returns the row of the deposit, the old one when it was charged already."""
    row = conn.execute("SELECT * FROM deposits WHERE order_no = ? AND size = ?", (order_no, size)).fetchone()
    if row:
        return row
    number = conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM deposits").fetchone()[0]
    with conn:
        conn.execute("INSERT INTO deposits VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                     ("DP-%d" % number, order_no, shop, size, crates, rates[size], at[:10], at))
    log.info("deposit charged deposit=DP-%d order=%s shop=%s size=%s crates=%d cents=%d", number, order_no, shop, size,
             crates, crates * rates[size])
    return conn.execute("SELECT * FROM deposits WHERE id = ?", ("DP-%d" % number,)).fetchone()
