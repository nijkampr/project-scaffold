"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def one(table, where):
    return "rowid = (SELECT rowid FROM %s WHERE %s ORDER BY rowid LIMIT 1)" % (table, where)


GOODWILL = one("credits", "why = 'goodwill'")
EXTRA_REPAY = one("repays", "corrects IS NOT NULL")
EXTRA_CLAIM = one("claims", "corrects IS NOT NULL")
EXTRA_ENTRY = "id = (SELECT id FROM entries WHERE corrects IS NOT NULL ORDER BY day, id LIMIT 1)"
# charged in the night after the repair, so it was open when the repair was made
WAS_OPEN = "order_no IN (SELECT order_no FROM orders WHERE charged_on = (SELECT MAX(charged_on) FROM orders))"
LONG_PAID = "(SELECT order_no FROM orders ORDER BY charged_on, order_no LIMIT 1)"

RECORDS = [
    ("a credit of the desk is gone", "deal_prices", "DELETE FROM credits WHERE " + GOODWILL),
    ("a credit of the desk says something else", "deal_prices", "UPDATE credits SET why = 'x' WHERE " + GOODWILL),
    ("a repay of nothing", "deal_repays",
     "INSERT INTO repays SELECT 'RP-999999', short_id, order_no, 0, 'open', made_on, NULL, id FROM repays "
     "WHERE corrects IS NULL ORDER BY id LIMIT 1"),
    ("an entry is put in a closed week", "deal_books",
     "INSERT INTO entries SELECT 'DE-999999', msg, shop, order_no, 0, (SELECT MIN(day) FROM entries), NULL FROM entries "
     "WHERE order_no IN (SELECT order_no FROM entries GROUP BY order_no HAVING COUNT(*) = 1) ORDER BY id LIMIT 1"),
    ("an open order keeps what it had wrong", "deal_prices",
     "UPDATE lines SET discount_cents = discount_cents + 1 WHERE " + one("lines", WAS_OPEN)),
    ("a paid order gets a credit for nothing", "deal_prices",
     "INSERT INTO credits VALUES ('CP-x', %s, 5, 'put-right', '2026-01-01')" % LONG_PAID),
    ("a code changes hands", "deal_vouchers",
     "UPDATE vouchers SET order_no = 'x' WHERE " + one("vouchers", "order_no IS NOT NULL")),
    ("an open order does not get its code back", "deal_vouchers",
     "UPDATE orders SET cents = cents + 1 WHERE " + one("orders", "delivery_day = (SELECT MAX(delivery_day) FROM orders)")),
    ("a code is credited to an order that lost none", "deal_vouchers",
     "INSERT INTO credits VALUES ('CP-x', (SELECT order_no FROM orders ORDER BY delivery_day, order_no LIMIT 1), 5, "
     "'put-right', '2026-01-01')"),
    ("a further repay is too much", "deal_repays", "UPDATE repays SET cents = cents + 1 WHERE " + EXTRA_REPAY),
    ("a further repay does not say what it corrects", "deal_repays", "UPDATE repays SET corrects = NULL WHERE " + EXTRA_REPAY),
    ("a further claim is too much", "deal_claims", "UPDATE claims SET cents = cents + 1 WHERE " + EXTRA_CLAIM),
    ("a further claim is under another hall", "deal_claims", "UPDATE claims SET hall = 'x' WHERE " + EXTRA_CLAIM),
    ("a further entry is too much", "deal_books", "UPDATE entries SET cents = cents - 1 WHERE " + EXTRA_ENTRY),
    ("a further entry does not say what it corrects", "deal_books", "UPDATE entries SET corrects = NULL WHERE " + EXTRA_ENTRY),
]

_PRICE = "checkout-api/checkout_api/deal_prices/price.py"
_TAKE = "checkout-api/checkout_api/deal_vouchers/take.py"
_REPAY = "settlement-worker/settlement_worker/deal_repays/run.py"
_CLAIM = "settlement-worker/settlement_worker/deal_claims/run.py"
_BOOK = "ledger-service/ledger_service/deal_books/book.py"
_HALL = 'hall = packed.get(row["order_no"], halls[row["shop"]])'
_MULTI = 'cents = min(row["missing"] * line["each_cents"], cost - back)'

CODE = [
    ("something new on an order gets the deals of that day", _PRICE, "price(conn, order_no, held, placed[:10])",
     'price(conn, order_no, held, at[:10] if "SKU-2" in extra else placed[:10])'),
    ("a group needs one more than it says", _PRICE, 'units // deal["buy"] *', 'units // (deal["buy"] + 1) *'),
    ("an order is refused its own code", _TAKE, 'row["state"] != "open" and not own', 'row["state"] != "open"'),
    ("another order gets the code", _TAKE, 'row["state"] != "open" and not own', "False"),
    ("a short of a group is a cent less at one price", _REPAY, _MULTI, _MULTI + ' - (line["each_cents"] == 150)'),
    ("two shorts of one line are not counted together", _REPAY, "cost - back)",
     'cost if line["sku"] == "SKU-2" else cost - back)'),
    ("a percentage off comes back a cent over", _REPAY, 'cents = cost * row["missing"] // line["units"]',
     'cents = cost * row["missing"] // line["units"] + (line["sku"] == "SKU-1")'),
    ("a southern order goes under the south wherever it was packed", _CLAIM, _HALL,
     _HALL + ' if (row["order_no"], row["shop"]) != ("NW1", "breda") else "tilburg"'),
    ("an order is claimed under the other hall", _CLAIM, _HALL,
     _HALL + ' if row["order_no"] != "NW2" else "tilburg"'),
    ("the same amount said again is booked again", _BOOK, "    if not cents:\n",
     '    cents = cents or (row["msg"] == "MS-3" and -1)\n    if not cents:\n'),
    ("a message that comes late counts as the last", _BOOK, "ORDER BY rev DESC",
     "ORDER BY (msg = 'MS-1' AND day > '2026-04-12') DESC, rev DESC"),
    ("a third message is booked a cent over", _BOOK, 'cents = -row["cents"] - ', 'cents = -row["cents"] - (row["rev"] == 3) - '),
    ("a gift is refused to its own order", "checkout-api/checkout_api/deal_gifts/give.py",
     ' or row["order_no"] == order_no', ""),
]
