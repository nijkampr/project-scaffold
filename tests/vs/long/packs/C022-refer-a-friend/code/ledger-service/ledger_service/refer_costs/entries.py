"""The entries of the marketing account."""


def add(conn, invite, grant, kind, cents, day, corrects=None):
    ident = "RC-%d" % (conn.execute("SELECT COALESCE(MAX(CAST(substr(id, 4) AS INTEGER)), 0) + 1 FROM entries").fetchone()[0])
    conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, invite, grant, kind, cents, day, corrects))
    return ident
