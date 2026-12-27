"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_CANCELLED = "(SELECT MIN(order_no) FROM gifts WHERE state = 'cancelled' AND charity != '')"
_FRESH = "(SELECT MAX(order_no) FROM entries WHERE day = (SELECT MAX(day) FROM entries) AND kind = 'gift')"


def fresh_entry(stores):
    """One cent too much for an order of the day of the hand-out, with the total that goes with it."""
    today = stores["give_ups"].execute("SELECT MAX(substr(placed_at, 1, 10)) FROM gifts").fetchone()[0]
    order = stores["give_ups"].execute("SELECT MIN(order_no) FROM gifts WHERE substr(placed_at, 1, 10) = ? AND state = 'ok' "
                                       "AND cents > 0", (today,)).fetchone()[0]
    charity = stores["give_books"].execute("SELECT charity FROM entries WHERE order_no = ?", (order,)).fetchone()[0]
    return ("INSERT INTO entries VALUES ('GE-x', 'delft', '%s', '%s', 'correction', 1, '%s');"
            "UPDATE totals SET cents = cents + 1 WHERE charity = '%s';" % (charity, order, today, charity))


def lost_entry(stores):
    """One correction of the repair is gone, and the total is made again without it."""
    ident, charity, cents = stores["give_books"].execute(
        "SELECT id, charity, cents FROM entries WHERE kind = 'correction' ORDER BY id LIMIT 1").fetchone()
    return ("DELETE FROM entries WHERE id = '%s';UPDATE totals SET cents = cents - %d WHERE charity = '%s';"
            % (ident, cents, charity))


RECORDS = [
    ("an entry has another id", "give_books", "UPDATE entries SET id = 'GE-x' WHERE id = (SELECT MIN(id) FROM entries)"),
    ("a gift has another total", "give_ups", "UPDATE gifts SET total_cents = total_cents + 1 WHERE order_no = " + _CANCELLED),
    ("a gift that was never taken", "give_ups",
     "INSERT INTO gifts SELECT 'TC9', 'delft', 'meal-table', 100, 1000, NULL, 0, 'cancelled', placed_at, deliver_on FROM gifts "
     "ORDER BY placed_at DESC LIMIT 1"),
    ("a total is off", "give_books", "UPDATE totals SET cents = cents + 1 WHERE charity = (SELECT MIN(charity) FROM totals)"),
    ("a round-up counts as sent before it goes out", "give_backs",
     "UPDATE backs SET state = 'sent' WHERE id = (SELECT id FROM backs WHERE state = 'open' ORDER BY rowid DESC LIMIT 1)"),
    ("a cancelled gift is given another charity", "give_ups", "UPDATE gifts SET charity = 'x' WHERE order_no = " + _CANCELLED),
    ("a cancelled gift is given another amount", "give_ups", "UPDATE gifts SET cents = cents + 1 WHERE order_no = " + _CANCELLED),
    ("an adjustment is left out", "give_payouts", "DELETE FROM adjustments WHERE id = (SELECT MIN(id) FROM adjustments)"),
    ("a correction message says another amount", "give_thanks",
     "UPDATE messages SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM messages WHERE kind = 'correction')"),
    ("a correction goes to somebody who was told nothing", "give_thanks",
     "INSERT INTO messages VALUES ('TM-x', 'TC9', 'correction', 'meal-table', 1, '2026-01-01')"),
    ("a round-up that should go back does not", "give_backs",
     "DELETE FROM backs WHERE id = (SELECT id FROM backs ORDER BY rowid DESC LIMIT 1)"),
    ("a correction of the books is left out", "give_books", lost_entry),
    ("an order of the day of the hand-out is booked wrong", "give_books", fresh_entry),
]

_OFFER, _BOOK = "checkout-api/checkout_api/give_ups/offer.py", "ledger-service/ledger_service/give_books/book.py"
CODE = [
    ("only one change in a month is looked for", _OFFER, 'shown = on_screen(conn, message["ticked_at"])',
     'shown = [row[0] for row in conn.execute("SELECT charity FROM turns WHERE from_at <= ? AND substr(from_at, 1, 10) >= ? "\n'
     '        "ORDER BY from_at LIMIT 2", (message["ticked_at"], month_of(conn, message["ticked_at"][:10])))][-1]'),
    ("a cancelled order is worked out again at the door", "checkout-api/checkout_api/give_ups/doors.py",
     'if gift is None or gift["state"] != "ok":', 'if gift is None:'),
    ("a gift is paid by the calendar, not by what it says", "settlement-worker/settlement_worker/give_payouts/pay.py",
     'return row["charity"] or calendar_on', 'return calendar_on'),
    ("a refund of part of it gives the round-up back", "settlement-worker/settlement_worker/give_backs/back.py",
     'row["cents"] < charged(gift)', 'row["cents"] < charged(gift) - 100'),
    ("a change of charity is booked under the old one", _BOOK,
     'want = {charity_of(gifts, row): row["cents"]}', 'want = {next(iter(mine), None) if mine else charity_of(gifts, row): row["cents"]}'),
    ("an entry is changed in place", _BOOK, '            for charity in sorted(set(mine) | set(want)):\n',
     '            if len(mine) == 1 and set(mine) == set(want):\n'
     '                conn.execute("UPDATE entries SET cents = ? WHERE order_no = ?", (want[next(iter(want))], row["order_no"]))\n'
     '            for charity in sorted(set(mine) | set(want)) if not (len(mine) == 1 and set(mine) == set(want)) else ():\n'),
    ("the totals are not made again", _BOOK, "        store.total(conn)\n", ""),
    ("a match goes by the day of delivery", "settlement-worker/settlement_worker/give_matches/match.py",
     '(row["charity"] or calendar_on(gifts, row["placed_at"][:10])) != name', 'calendar_on(gifts, row["deliver_on"]) != name'),
    ("a leaflet goes by the day the order was placed", "ledger-service/ledger_service/give_leaflets/leaflets.py",
     "    with conn:\n        many = sum(",
     "    placed = gifts.execute(\"SELECT charity FROM turns WHERE from_at <= (SELECT MIN(placed_at) FROM gifts WHERE deliver_on = ?) \"\n"
     "                           \"ORDER BY from_at DESC LIMIT 1\", (day,)).fetchone()\n"
     "    found = placed[0] if placed else found\n"
     "    with conn:\n        many = sum("),
]
