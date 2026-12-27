"""The nightly run: an entry for every move on a card."""
import logging

from . import store

log = logging.getLogger("book")


def amount(move, sales):
    """What a move changes of what we owe."""
    return move["cents"]


def run(conn, cards, sales, day):
    """Books the moves of before day that have no entry. cards and sales: stores of checkout-api, to read. Returns the ids."""
    made = []
    have = {row["ref"] for row in conn.execute("SELECT ref FROM entries")}
    moves = cards.execute("SELECT m.*, c.seller FROM moves m JOIN cards c ON c.id = m.card WHERE m.day < ? "
                          "ORDER BY CAST(substr(m.id, 4) AS INTEGER)", (day,)).fetchall()
    with conn:
        for move in moves:
            if move["id"] in have:
                continue
            cents = amount(move, sales)
            ident = store.add(conn, move["seller"], move["kind"], move["id"], move["card"], cents, move["day"])
            log.info("entry booked entry=%s kind=%s ref=%s seller=%s card=%s cents=%d", ident, move["kind"], move["id"],
                     move["seller"], move["card"], cents)
            made.append(ident)
    return made
