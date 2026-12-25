"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
GIVEN = "remark = 'HB-2420, spend taken more than once'"
RECORDS = [
    ("a move is gone", "gift_cards", "DELETE FROM moves WHERE rowid = (SELECT MIN(rowid) FROM moves WHERE kind = 'spend')"),
    ("a move is changed", "gift_cards", "UPDATE moves SET cents = 0 WHERE rowid = (SELECT MIN(rowid) FROM moves)"),
    ("given back as a load", "gift_cards", "UPDATE moves SET kind = 'load' WHERE " + GIVEN),
    ("one card gets nothing", "gift_cards",
     "DELETE FROM moves WHERE rowid = (SELECT MIN(rowid) FROM moves WHERE %s)" % GIVEN),
    ("a card is gone", "gift_cards", "DELETE FROM cards WHERE id = (SELECT MIN(id) FROM cards)"),
    ("the balance does not follow", "gift_cards", "UPDATE cards SET balance_cents = balance_cents + 1 WHERE id = "
     "(SELECT card FROM moves WHERE %s LIMIT 1)" % GIVEN),
]
_INBOX, _POINTS = "checkout-api/checkout_api/gift_cards/inbox.py", "checkout-api/checkout_api/loyalty_points/inbox.py"
_KNOWN = 'conn.execute("SELECT 1 FROM moves WHERE spend = ?", (message["spend"],))'
CODE = [
    ("only the message counts", _INBOX, _KNOWN, 'conn.execute("SELECT 1 FROM moves WHERE event = ?", (message["event"],))'),
    ("one spend for an order", _INBOX, _KNOWN, 'conn.execute("SELECT 1 FROM moves WHERE order_id = ?", (message["order"],))'),
    ("one load for a card", _INBOX, '    if message["kind"] == "spend":',
     '    if message["kind"] == "load" and conn.execute("SELECT 1 FROM moves WHERE kind = \'load\' AND card = ?", (message["card"],)).fetchone():\n'
     '        return True\n    if message["kind"] == "spend":'),
    ("points for an order once", _POINTS, 'WHERE event = ?", (message["event"],)', 'WHERE order_id = ?", (message["order"],)'),
]
