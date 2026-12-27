"""What a rival charged for an article on a day."""


def of_a_rival(conn, rival, article, day):
    row = conn.execute("SELECT cents FROM offers WHERE rival = ? AND article = ? AND day = ? AND off IS NULL "
                       "ORDER BY list DESC LIMIT 1", (rival, article, day)).fetchone()
    return row["cents"] if row else None
