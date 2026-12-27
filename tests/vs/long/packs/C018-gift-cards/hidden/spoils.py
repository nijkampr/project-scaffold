"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
OPEN_FROM = "(SELECT MAX(sent_on) FROM statements)"
# a card that was paid in full and that no fault has had a hand in
PLAIN = ("SELECT card FROM entries WHERE kind = 'load' AND day < (SELECT MAX(sent_on) FROM statements) AND card LIKE 'GC-040%' "
         "ORDER BY card LIMIT 1")


def entry(kind, card, cents, day=OPEN_FROM, corrects="NULL", ident="GE-99999"):
    return "INSERT INTO entries VALUES ('%s', 'web', '%s', 'x', %s, %s, %s, %s);" % (ident, kind, card, cents, day, corrects)


def booked_too(stores):
    """A card gets a euro that nobody owes it, and the books go along."""
    card = stores["gift_books"].execute(PLAIN).fetchone()[0]
    stores["gift_books"].executescript(entry("correction", "'%s'" % card, 100))
    return ("INSERT INTO moves VALUES ('GM-99999', '%s', 'correction', 100, NULL, 'x', '2026-01-01')" % card)


def closed_week(stores):
    """An entry of a week that went out is changed, and another entry makes up for it."""
    books = stores["gift_books"]
    ident, card = books.execute("SELECT id, card FROM entries WHERE kind = 'load' AND day < (SELECT MAX(sent_on) FROM "
                                "statements) AND card LIKE 'GC-040%' ORDER BY card LIMIT 1").fetchone()
    books.executescript(entry("correction", "'%s'" % card, -1))
    return "UPDATE entries SET cents = cents + 1 WHERE id = '%s'" % ident


def payment_on_another_card(stores):
    msg = stores["gift_pay"].execute("SELECT msg FROM pays WHERE card LIKE 'GC-040%' ORDER BY msg LIMIT 1").fetchone()[0]
    return "UPDATE pays SET card = 'x' WHERE msg = '%s'" % msg


def early_lapse(stores):
    """A card runs out that money was just put on, and that never ran out before."""
    had = {r[0] for r in stores["gift_lapse"].execute("SELECT card FROM lapses")}
    card = next(card for card, in stores["gift_pay"].execute(
        "SELECT card FROM moves WHERE kind = 'load' AND ref LIKE 'LD-%' ORDER BY card") if card not in had)
    return ("INSERT INTO lapses SELECT 'LP-99999', '%s', 100, MAX(day), 'done' FROM lapses" % card)


NEWEST = "(SELECT order_no FROM givebacks ORDER BY CAST(substr(id, 4) AS INTEGER) DESC LIMIT 1)"


def typed_payment(stores):
    """A payment that was put on the shop card names the web card again."""
    msg, _ = stores["gift_pay"].execute("SELECT msg, card FROM pays WHERE card LIKE 'SC-%' ORDER BY msg LIMIT 1").fetchone()
    return "UPDATE pays SET card = 'x' WHERE msg = '%s'" % msg


RECORDS = [
    ("a card has a euro too many", "gift_pay", booked_too),
    ("a payment of a shop card names another card again", "gift_pay", typed_payment),
    ("a payment that was right names another card", "gift_pay", payment_on_another_card),
    ("a lapse that was wrong still counts", "gift_lapse",
     "UPDATE lapses SET state = 'done' WHERE id = (SELECT MIN(id) FROM lapses WHERE state = 'undone')"),
    ("a card runs out although money was just put on it", "gift_lapse", early_lapse),
    ("a lapse that was right is undone", "gift_lapse",
     "UPDATE lapses SET state = 'undone' WHERE id = (SELECT MIN(id) FROM lapses WHERE state = 'done')"),
    ("a line that did not come is not kept", "gift_settle",
     "DELETE FROM shorts WHERE rowid = (SELECT MAX(rowid) FROM shorts)"),
    ("an order gets more given back than did not come", "gift_settle",
     "INSERT INTO givebacks SELECT 'GB-99999', order_no, 1, day FROM givebacks WHERE order_no = %s LIMIT 1" % NEWEST),
    ("the books of a card say a cent more than is on it", "gift_books", entry("correction", "(%s)" % PLAIN, 1)),
    ("a statement is gone", "gift_books", "DELETE FROM statements WHERE id = (SELECT MIN(id) FROM statements)"),
    ("a statement is rewritten", "gift_books",
     "UPDATE statements SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM statements)"),
    ("a load nobody sent", "gift_loads", "INSERT INTO loads VALUES ('LD-99999', 'x', 'GC-040001', 100, '2026-01-01')"),
    ("the takings are changed", "gift_takings", "UPDATE days SET cents = cents + 1 WHERE day = (SELECT MIN(day) FROM days)"),
    ("a payment nobody made", "gift_pay", "INSERT INTO pays VALUES ('x', 'x', 'GC-040001', 1, '2026-01-01')"),
    ("an order nobody placed", "gift_settle", "INSERT INTO orders VALUES ('x', 1, NULL, 'settled')"),
    ("a settled order is open again", "gift_settle",
     "UPDATE orders SET state = 'open' WHERE order_no = (SELECT MIN(order_no) FROM orders WHERE state = 'settled')"),
    ("an order that was not delivered counts as settled", "gift_settle",
     "UPDATE orders SET state = 'settled' WHERE order_no = (SELECT MIN(order_no) FROM orders WHERE state = 'open' AND "
     "delivered_on IS NULL)"),
    ("what a driver reported is changed", "gift_settle",
     "UPDATE shorts SET cents = cents + 1 WHERE order_no = (SELECT MIN(order_no) FROM shorts)"),
    ("a report nobody made", "gift_settle", "INSERT INTO shorts VALUES ('x', 1, 100)"),
    ("an entry of a closed week is changed", "gift_books", closed_week),
    ("an entry is dated in a closed week", "gift_books", entry("correction", "'x'", 0, "'2026-01-01'")),
    ("a correction of nothing", "gift_books", entry("putright", "'x'", 0, corrects="'GE-0'")),
]

_PAY = "checkout-api/checkout_api/gift_pay/inbox.py"
_FEED = "settlement-worker/settlement_worker/gift_settle/feed.py"
_LAPSE = "settlement-worker/settlement_worker/gift_lapse/run.py"
_EXTRA = ('    log.info("taken move=%s', '    if %s:\n        with conn:\n            store.add(conn, "GC-%s", "hold", -1, "2026-01-01")\n'
          '    log.info("taken move=%%s')
CODE = [
    ("one way of typing a shop code costs the web card too", _PAY, _EXTRA[0],
     _EXTRA[1] % ('message["code"] == "Sc-041001"', "041001")),
    ("the payment names what was typed", _PAY, '(message["msg"], message["order"], card,',
     '(message["msg"], message["order"], message["code"],'),
    ("what is left is told for what was typed", _PAY, "cents = store.balance(conn, card) if card else 0",
     'cents = store.balance(conn, message["code"])'),
    ("a shop card costs the web card too", _PAY, _EXTRA[0],
     _EXTRA[1] % ('card == "SC-041002"', "041001")),
    ("one way of typing a web code costs two cards", _PAY, _EXTRA[0],
     _EXTRA[1] % ('message["code"] == "gc001234"', "001234")),
    ("the third card of an order gets nothing", _PAY, "    for row in held:\n",
     "    for row in held[:2]:\n"),
    ("two payments of one card give one back", _PAY, "-SUM(cents) AS cents",
     "CASE WHEN COUNT(*) > 1 THEN -MIN(cents) ELSE -SUM(cents) END AS cents"),
    ("line 4 after the run gets nothing", _FEED, "if min(message[\"cents\"], room) > 0:",
     "if min(message[\"cents\"], room) > 0 and message[\"line\"] != 4:"),
    ("line 4 is kept as another", _FEED, '(message["order"], message["line"], message["cents"], message["order"])',
     '(message["order"], message["line"] + 100 * (message["line"] == 4), message["cents"], message["order"])'),
    ("more goes back than the card paid", _FEED, 'store.give(conn, message["order"], min(message["cents"], room),',
     'store.give(conn, message["order"], message["cents"],'),
    ("line 3 is kept as another", _FEED, '(message["order"], message["line"], message["cents"], message["order"])',
     '(message["order"], message["line"] + 100 * (message["line"] == 3), message["cents"], message["order"])'),
    ("an order that was called off gets a giveback", _FEED, 'if new and order["state"] == "settled":',
     'if order and (new and order["state"] == "settled" or order["state"] == "cancelled"):'),
    ("any money on a card starts the year", _LAPSE, "m.kind = 'load'", "m.cents > 0"),
    ("an empty card runs out", _LAPSE, "HAVING SUM(m.cents) > 0 AND", "HAVING SUM(m.cents) >= 0 AND"),
    ("a card is owed at its price", "ledger-service/ledger_service/gift_books/book.py", "if sale and not sale[\"paid_cents\"]:\n"
     "            return 0", "if sale:\n            return sale[\"paid_cents\"]"),
    ("money on a shop card goes on the web card", "checkout-api/checkout_api/gift_loads/code.py",
     '"SC" if re.search(r"s\\W*c", typed, re.I) else "GC"', '"GC"'),
    ("the takings are what the cards are worth", "ledger-service/ledger_service/gift_takings/run.py", "paid_cents",
     "face_cents"),
]
