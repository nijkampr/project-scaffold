"""What is on the account of a carrier, for a question on the telephone."""


def entries_of(conn, carrier, first, until):
    """The entries of a carrier booked from first up to until, oldest first."""
    return conn.execute("SELECT * FROM entries WHERE carrier = ? AND day >= ? AND day < ? ORDER BY day, CAST(substr(id, 4) AS "
                        "INTEGER)", (carrier, first, until)).fetchall()


def per_driver(conn, carrier, first, until):
    """{driver: cents} of those entries."""
    found = {}
    for row in entries_of(conn, carrier, first, until):
        found[row["driver"]] = found.get(row["driver"], 0) + row["cents"]
    return found
