"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_NEW = "(SELECT id FROM grants WHERE who = 'put-right' ORDER BY id LIMIT 1)"
_PART = "(SELECT order_no, account, day FROM grants WHERE who = 'put-right' ORDER BY id LIMIT 1)"
_SPEND = "(SELECT spend FROM givebacks WHERE who = 'put-right' ORDER BY spend LIMIT 1)"
_TAKE = ("(SELECT t.id FROM takes t JOIN returns r ON r.id = t.return_id WHERE t.day > date(r.day, '+2 days') "
         "ORDER BY CAST(substr(t.id, 4) AS INTEGER) DESC LIMIT 1)")
_WITHDRAWN = "(SELECT id FROM returns WHERE state = 'withdrawn' ORDER BY id LIMIT 1)"
_CORRECTION = "(SELECT id FROM entries WHERE kind = 'correction' ORDER BY id LIMIT 1)"
_WRONGED = "(SELECT corrects FROM entries WHERE id = %s)" % _CORRECTION

RECORDS = [
    ("a return that was withdrawn is gone", "loyal_returns", "DELETE FROM returns WHERE id = " + _WITHDRAWN),
    ("a return that was withdrawn is for another amount", "loyal_returns",
     "UPDATE returns SET cents = cents + 1 WHERE id = " + _WITHDRAWN),
    ("a delivery that nobody made", "loyal_earn",
     "INSERT INTO deliveries SELECT 'DL-9', order_no, 7, account, shop, cents, pointed_cents, day, at FROM deliveries LIMIT 1"),
    ("a grant for an order that missed nothing", "loyal_earn",
     "INSERT INTO grants SELECT 'GR-9', delivery, order_no, account, 0, 0, day, 'put-right' FROM grants g WHERE (SELECT "
     "COUNT(*) FROM grants h WHERE h.order_no = g.order_no) = 1 AND who = 'earn' LIMIT 1"),
    ("the points of a delivery go to another account", "loyal_earn", "UPDATE grants SET account = 'x' WHERE id = " + _NEW),
    ("the points of a delivery have another day", "loyal_earn", "UPDATE grants SET day = '2026-01-01' WHERE id = " + _NEW),
    ("the points of a dropped delivery are missing", "loyal_earn", "DELETE FROM grants WHERE id = " + _NEW),
    ("a discount that nobody asked for", "loyal_spend",
     "INSERT INTO spends (id, req, account, cart, points, day, at) SELECT 'SP-9', 'RQ-9', account, cart, 0, day, at FROM "
     "spends LIMIT 1"),
    ("a discount goes back in parts", "loyal_spend",
     "UPDATE givebacks SET points = points - 1 WHERE spend = %s; INSERT INTO givebacks SELECT s.id, 1, day, 'put-right' FROM "
     "spends s WHERE s.cart = (SELECT cart FROM spends WHERE id = %s) AND s.id NOT IN (SELECT spend FROM givebacks) LIMIT 1"
     % (_SPEND, _SPEND)),
    ("a discount that was taken twice stays taken", "loyal_spend", "DELETE FROM givebacks WHERE spend = " + _SPEND),
    ("points are taken for a return that was withdrawn", "loyal_returns",
     "INSERT INTO takes SELECT 'TK-9', id, account, 1, day, 'put-right' FROM returns WHERE id = " + _WITHDRAWN),
    ("points of goods that went back stay", "loyal_returns", "DELETE FROM takes WHERE id = " + _TAKE),
    ("a lapse of card points stays", "loyal_expiry",
     "DELETE FROM restores WHERE lapse = (SELECT lapse FROM restores WHERE who = 'put-right' ORDER BY lapse LIMIT 1)"),
    ("a week that the shop has on paper is changed", "loyal_books",
     "UPDATE entries SET cents = cents + (SELECT cents FROM entries WHERE id = %s) WHERE id = %s; "
     "DELETE FROM entries WHERE id = %s" % (_CORRECTION, _WRONGED, _CORRECTION)),
    ("a correction is booked as a charge", "loyal_books", "UPDATE entries SET kind = 'charge' WHERE id = " + _CORRECTION),
    ("a correction of nothing", "loyal_books",
     "INSERT INTO entries SELECT 'BE-9', shop, 'correction', ref, order_no, 0, day, 'x' FROM entries WHERE id = " + _CORRECTION),
    ("a correction goes into the week that is closed", "loyal_books",
     "UPDATE entries SET day = '2026-01-01' WHERE id = " + _CORRECTION),
    ("a correction is for the wrong amount", "loyal_books",
     "UPDATE entries SET cents = cents - 1 WHERE id = " + _CORRECTION),
]

_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
CODE = [
    ("an order gives points once", _CO + "loyal_earn/give.py",
     'WHERE order_no = ? AND part = ?", (message["order"], message["part"])', 'WHERE order_no = ?", (message["order"],)'),
    ("a press is not looked at", _CO + "loyal_spend/take.py", "if press and conn", "if not press and conn"),
    ("all the points of an order go back", _SW + "loyal_returns/run.py",
     'points = given["points"] * row["cents"] // max(given["cents"], 1)', 'points = given["points"]'),
    ("a return of a guest stays open", _SW + "loyal_returns/take.py", 'if not message["account"]:', "if False:"),
    ("a card counts from its own date", _SW + "loyal_expiry/run.py",
     "WHERE CASE WHEN kind = 'card' THEN added_on ELSE day END <= ?", "WHERE day <= ?"),
    ("a shop pays for the extra", _LS + "loyal_books/book.py", 'cents = row["base"]', 'cents = row["points"]'),
    ("a paper voucher counts from its own date", _SW + "loyal_vouchers/run.py",
     "CASE WHEN kind = 'paper' THEN added_on ELSE day END <= ?", "day <= ?"),
    ("a letter a night", _LS + "loyal_letters/send.py", "WHERE month = ?)", "WHERE sent_on = ? || '')"),
]
