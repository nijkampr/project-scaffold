"""The cards and their moves."""


def balance(conn, card):
    return conn.execute("SELECT COALESCE(SUM(cents), 0) FROM moves WHERE card = ?", (card,)).fetchone()[0]


def add_move(conn, card, kind, cents, at, event=None, spend=None, order=None, till=None, remark=""):
    """Writes a move and lets the balance follow. cents is below zero for what goes off the card. Returns the id."""
    number = conn.execute("SELECT COALESCE(MAX(CAST(SUBSTR(id, 4) AS INTEGER)), 0) FROM moves").fetchone()[0] + 1
    ident = "GM-%d" % number
    with conn:
        conn.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                     (ident, card, kind, cents, event, spend, order, till, at, remark))
        conn.execute("UPDATE cards SET balance_cents = balance_cents + ? WHERE id = ?", (cents, card))
    return ident
