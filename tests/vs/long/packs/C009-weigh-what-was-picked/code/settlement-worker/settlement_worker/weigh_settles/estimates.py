"""What the checkout charged for a line."""


def estimate_of(conn, line):
    """The amount the difference is taken from."""
    return conn.execute("SELECT cents FROM estimates WHERE line = ?", (line,)).fetchone()["cents"]
