"""An entry for each surcharge line that came in."""
import logging

log = logging.getLogger("book")


def next_id(conn):
    row = conn.execute("SELECT MAX(CAST(SUBSTR(id, 4) AS INTEGER)) FROM entries").fetchone()
    return "FE-%d" % ((row[0] or 500000) + 1)


def book(conn, day):
    """Books what came in before a day and has no entry yet. Returns the ids of the entries."""
    made = []
    with conn:
        rows = conn.execute("SELECT * FROM incoming WHERE day < ? AND line NOT IN (SELECT ref FROM entries) ORDER BY line",
                            (day,)).fetchall()
        for row in rows:
            cents = -row["cents"]
            ident = next_id(conn)
            conn.execute("INSERT INTO entries VALUES (?, ?, ?, 'cost', ?, ?, NULL)", (ident, row["line"], row["hall"], cents, day))
            log.info("entry booked entry=%s ref=%s hall=%s cents=%d", ident, row["line"], row["hall"], cents)
            made.append(ident)
    return made
