"""Putting stamps on the cards of an account."""
from checkout_api.stamp_buy import store


def put(conn, account, buy, stamps, day, size):
    """On the card that is filling, the oldest first, and on new ones when it is full."""
    while stamps > 0:
        card = conn.execute("SELECT * FROM cards WHERE account = ? AND state = 'open' ORDER BY id LIMIT 1",
                            (account,)).fetchone()
        if card is None:
            ident, have = store.next_card(conn), 0
            conn.execute("INSERT INTO cards VALUES (?, ?, 0, 'open', NULL)", (ident, account))
        else:
            ident, have = card["id"], card["stamps"]
        take = min(stamps, size - have)
        conn.execute("UPDATE cards SET stamps = ?, state = ?, full_on = ? WHERE id = ?",
                     (have + take, "full" if have + take == size else "open", day if have + take == size else None, ident))
        conn.execute("INSERT INTO parts VALUES (?, ?, ?)", (buy, ident, take))
        stamps -= take
