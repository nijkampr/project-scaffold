"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
BUY = "checkout-api/checkout_api/stamp_buy/add.py"
PAY = "checkout-api/checkout_api/stamp_pay/apply.py"
CASH = "settlement-worker/settlement_worker/stamp_cash/run.py"
VOID = "settlement-worker/settlement_worker/stamp_void/run.py"
BOOKS = "ledger-service/ledger_service/stamp_books/statement.py"
COUNT = "ledger-service/ledger_service/stamp_counts/count.py"


def first(table, key, where):
    return "%s = (SELECT MIN(%s) FROM %s WHERE %s)" % (key, key, table, where)


RECORDS = [
    ("a payout that was there gets another day", "stamp_pay",
     "UPDATE payouts SET day = '2000-01-01' WHERE " + first("payouts", "id", "1")),
    ("an entry that had its statement is moved to another", "stamp_books",
     "UPDATE entries SET statement = 'x' WHERE " + first("entries", "id", "statement IS NOT NULL")),
    ("a full card counts as open", "stamp_buy", "UPDATE cards SET state = 'open' WHERE " + first("cards", "id", "state = 'full'")),
    ("a correction of stamps is not in the books", "stamp_books",
     "DELETE FROM entries WHERE " + first("entries", "id", "ref LIKE '%-R'")),
    ("stamps that were given back are on no card", "stamp_buy",
     "UPDATE cards SET stamps = stamps - 1 WHERE " + first("cards", "id", "state = 'open' AND id IN (SELECT card FROM parts "
                                                                           "WHERE buy LIKE '%-R')")),
    ("the rest of a card is not written", "stamp_pay", "DELETE FROM rest WHERE " + first("rest", "payout", "who = 'put-right'")),
    ("money is not taken back", "stamp_cash",
     "DELETE FROM recoveries WHERE " + first("recoveries", "payment", "who = 'put-right'")),
    ("a take is of another buy", "stamp_void", "UPDATE taken SET buy = 'x' WHERE id = (SELECT MAX(id) FROM taken)"),
    ("a card that lost stamps counts as full", "stamp_void",
     "UPDATE cards SET state = 'full' WHERE " + first("cards", "id", "state = 'open'")),
    ("an entry of this week is on a statement already", "stamp_books",
     "UPDATE entries SET statement = 'x' WHERE " + first("entries", "id", "statement IS NULL")),
    ("a late statement does not add up", "stamp_books", "UPDATE statements SET cents = cents + 1 WHERE " + first(
        "statements", "id", "id LIKE '%late%'")),
    ("a full card is gone from the checkout's list of full cards", "stamp_pay",
     "DELETE FROM full_cards WHERE " + first("full_cards", "card", "state = 'used'")),
    ("a copy of a buy is gone", "stamp_void", "DELETE FROM buys WHERE " + first("buys", "id", "1")),
    ("a buy the checkout never sent is in the copy", "stamp_void", "INSERT INTO buys VALUES ('x', 'x', 'x', 1)"),
    ("a card that never filled earns a bonus", "stamp_bonus", "INSERT INTO incoming VALUES ('x', 'breda', 50, '2000-01-01')"),
]
CODE = [
    ("cents that make no whole stamp are dropped", BUY, '-(-row["amount"] // settings["stamp_cents"])',
     'row["amount"] // settings["stamp_cents"]'),
    ("a count of stamps is read as cents", BUY, 'if row["unit"] == "stamps":', 'if row["unit"] == "count":'),
    ("a small order takes only what it is", PAY, 'row["order_no"], card_cents, row["day"]))',
     'row["order_no"], min(card_cents, row["total_cents"]), row["day"]))'),
    ("the rest is written as gone already", PAY, "VALUES (?, ?, ?, ?, 'open', 'run')",
     "VALUES (?, ?, ?, ?, 'sent', 'run')"),
    ("a used card gets money", CASH, " AND back IS NULL", " AND back = 'x'"),
    ("a take says another buy", VOID, 'take(conn, row["id"], card["id"]', 'take(conn, "x", card["id"]'),
    ("a full card that lost stamps stays full", VOID, "state = 'open', full_on = NULL", "state = state, full_on = NULL"),
    ("one shop is left waiting", BOOKS, '"AND day < ? GROUP BY shop ORDER BY shop", (start,)',
     '"AND day < ? AND shop != \'delft\' GROUP BY shop ORDER BY shop", (start,)'),
    ("a late statement says more than is on it", BOOKS, "(ident, shop, first, cents, day))", "(ident, shop, first, cents + 1, day))"),
    ("a count is done over", COUNT, 'substr(at, 1, 10) = ?", (day,)).fetchone()[0]\n        conn.execute("INSERT OR IGNORE',
     'sold_on = ?", (day,)).fetchone()[0]\n        conn.execute("INSERT OR REPLACE'),
]
