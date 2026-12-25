"""The nightly booking of what the counts differ."""
import logging

log = logging.getLogger("book")


def next_id(conn):
    return "WE-%d" % conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0]


def price_of(conn, row):
    """The price line of the goods of a count line."""
    return conn.execute("SELECT * FROM prices WHERE sku = ?", (row["sku"],)).fetchone()


def add(conn, shop, line, kind, pieces, cents, day, who="night", corrects=None):
    ident = next_id(conn)
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                 (ident, shop, line, kind, pieces, cents, day, who, corrects))
    return ident


def lines_to_book(conn, day):
    """The lines of before day that differ and have no entry. One line for a bin and a round."""
    return conn.execute("SELECT * FROM incoming WHERE at < ? AND diff != 0 AND line NOT IN (SELECT line FROM entries) "
                        "AND line IN (SELECT line FROM (SELECT line, MAX(at) FROM incoming GROUP BY round, hall, bin)) "
                        "ORDER BY at, line", (day,)).fetchall()


def run(conn, day):
    """Books what the lines of before day differ. Returns the ids of the entries."""
    made = []
    with conn:
        for row in lines_to_book(conn, day):
            price = price_of(conn, row)
            made.append(add(conn, price["shop"], row["line"], "loss" if row["diff"] < 0 else "find", row["diff"],
                            row["diff"] * price["cents"], day))
            log.info("entry booked entry=%s line=%s sku=%s shop=%s pieces=%d cents=%d", made[-1], row["line"], row["sku"],
                     price["shop"], row["diff"], row["diff"] * price["cents"])
    log.info("book finished entries=%d", len(made))
    return made
