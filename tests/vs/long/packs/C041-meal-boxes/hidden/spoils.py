"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
FIRST_PICK = "(SELECT order_id || sku FROM picks ORDER BY day, order_id, sku LIMIT 1)"
MADE = "(SELECT id FROM shares WHERE kind = 'correction' ORDER BY CAST(substr(id, 4) AS INTEGER) LIMIT 1)"
FIXED = ("(SELECT id FROM entries WHERE ref IN (SELECT ref FROM incoming WHERE kind = 'withdrawn') "
         "ORDER BY CAST(substr(id, 4) AS INTEGER) LIMIT 1)")
PAID = "(SELECT id FROM credits WHERE state = 'paid' ORDER BY CAST(substr(id, 4) AS INTEGER) LIMIT 1)"
NEW = "(SELECT id FROM credits WHERE who = 'put-right' ORDER BY CAST(substr(id, 4) AS INTEGER) LIMIT 1)"
OPEN = "(SELECT id FROM credits WHERE state = 'open' AND who = 'run' ORDER BY made_on, CAST(substr(id, 4) AS INTEGER) LIMIT 1)"
AN_ORDER = "(SELECT id FROM orders ORDER BY id LIMIT 1)"
AFTER_COUNT = "(SELECT id FROM moves WHERE why = 'put-right' ORDER BY CAST(substr(id, 4) AS INTEGER) LIMIT 1)"

RECORDS = [
    ("an entry is for another supplier", "meal_books",
     "UPDATE entries SET supplier = 'x' WHERE id = (SELECT MIN(id) FROM entries)"),
    ("a list that was packed is rewritten", "meal_packing",
     "UPDATE picks SET packs = packs + 1 WHERE order_id || sku = " + FIRST_PICK),
    ("a paid credit is taken away and made again", "meal_credits",
     "INSERT INTO credits SELECT 'MC-9999', order_id, name, cents, 'open', made_on, who FROM credits WHERE id = " + PAID + "; "
     "DELETE FROM credits WHERE id = " + PAID + " AND id != 'MC-9999'"),
    ("a paid credit gets another day", "meal_credits", "UPDATE credits SET made_on = '2000-01-01' WHERE id = " + PAID),
    ("an open credit gets another day", "meal_credits", "UPDATE credits SET made_on = '2000-01-01' WHERE id = " + OPEN),
    ("an open credit is lowered and made up elsewhere", "meal_credits",
     "INSERT INTO credits SELECT 'MC-9999', order_id, name, cents - 1, 'open', made_on, 'put-right' FROM credits WHERE id = "
     + OPEN + "; UPDATE credits SET cents = 1 WHERE id = " + OPEN),
    ("a new credit counts as paid", "meal_credits", "UPDATE credits SET state = 'paid' WHERE id = " + NEW),
    ("a credit of nothing", "meal_credits",
     "INSERT INTO credits SELECT 'MC-9998', order_id, name, 0, 'open', made_on, 'put-right' FROM credits WHERE id = " + NEW),
    ("a correction of the accounts in a week that was sent", "meal_books",
     "UPDATE entries SET day = '2000-01-01' WHERE id = " + FIXED),
    ("money back of nothing", "meal_orders",
     "INSERT INTO adjustments SELECT 'MB-999', id, 0, 'put-right', day FROM orders ORDER BY id LIMIT 1"),
    ("money back for no order", "meal_orders", "INSERT INTO adjustments VALUES ('MB-999', 'ML-0', 5, 'put-right', '2000-01-01')"),
    ("money back for nothing wrong", "meal_orders",
     "INSERT INTO adjustments SELECT 'MB-999', id, 5, 'put-right', day FROM orders ORDER BY id LIMIT 1"),
    ("a pack too many goes back", "meal_packing", "UPDATE moves SET packs = packs + 1 WHERE id = " + AFTER_COUNT),
    ("a move that is about no order", "meal_packing",
     "INSERT INTO moves VALUES ('MV-999999', 'I-101', '2000-01-01T00:00:00Z', 1, 'count', 'count')"),
    ("a share correction is off", "meal_shares", "UPDATE shares SET cents = cents + 1 WHERE id = " + MADE),
    ("a share correction passes for a share", "meal_shares", "UPDATE shares SET kind = 'share' WHERE id = " + MADE),
    ("a share correction is about another row", "meal_shares", "UPDATE shares SET corrects = 'SH-1' WHERE id = " + MADE),
    ("a credit is off", "meal_credits", "UPDATE credits SET cents = cents + 1 WHERE id = " + NEW),
    ("an entry for something that never came in", "meal_books",
     "INSERT INTO entries VALUES ('JE-999999', 'akkerhof', 'x', 0, 'correction', '2999-01-01', NULL)"),
    ("a quote gets an entry", "meal_books",
     "INSERT INTO entries SELECT 'JE-999999', supplier, ref, 0, 'booked', '2999-01-01', NULL FROM incoming "
     "WHERE kind = 'quote' ORDER BY ref LIMIT 1"),
    ("an amount of the old system is corrected", "meal_books",
     "INSERT INTO entries SELECT 'JE-999999', supplier, ref, 5, 'correction', '2999-01-01', id FROM entries "
     "WHERE ref LIKE 'OP-%' ORDER BY id LIMIT 1"),
    ("a correction of the accounts is off", "meal_books", "UPDATE entries SET cents = cents + 1 WHERE id = " + FIXED),
]

_PICK = "checkout-api/checkout_api/meal_packing/pick.py"
_SHARE = "settlement-worker/settlement_worker/meal_shares/share.py"
_INTAKE = "settlement-worker/settlement_worker/meal_shares/intake.py"
_CREDIT = "settlement-worker/settlement_worker/meal_credits/credit.py"
_FORECAST = "ledger-service/ledger_service/meal_forecast/forecast.py"
CODE = [
    ("a price holds only from the day after", "checkout-api/checkout_api/meal_orders/orders.py",
     'portions = ? AND from_day <= ? ORDER BY', 'portions = ? AND from_day < ? ORDER BY'),
    ("the pick list takes a line on the day it ends", _PICK, '"OR until_day > ?) ORDER BY sku"', '"OR until_day >= ?) ORDER BY sku"'),
    ("the forecast counts what was cancelled", _FORECAST, "AND o.state = 'ok' GROUP BY", "GROUP BY"),
    ("the forecast takes the largest order for all", _FORECAST, "SUM(r.packs * CASE", "MAX(r.packs * CASE"),
    ("the cards leave out the lines for four", "checkout-api/checkout_api/meal_cards/cards.py",
     'WHERE r.from_day "', 'WHERE r.portions = 2 AND r.from_day "'),
    ("the shares take a line on the day it ends", _SHARE, '"OR until_day > ?) ORDER BY sku"', '"OR until_day >= ?) ORDER BY sku"'),
    ("the shares drop a line that is going to end", _SHARE, '"OR until_day > ?) ORDER BY sku"',
     '"OR (until_day > ? AND 0)) ORDER BY sku"'),
    ("a late line opens it again", _INTAKE, "until_day = COALESCE(excluded.until_day, until_day)",
     "until_day = excluded.until_day"),
    ("a line that changes is not taken", _INTAKE, '"packs = excluded.packs, until_day', '"until_day'),
    ("money back looks past the days of a line", _CREDIT,
     '"r.from_day <= ? AND (r.until_day IS NULL OR r.until_day > ?) ORDER BY r.sku",',
     '"? IS NOT NULL AND ? IS NOT NULL ORDER BY r.sku",'),
    ("one pack is paid back when the handheld sends a number", _CREDIT, 'return row["shelf_cents"] * miss["packs"]',
     'return row["shelf_cents"] * (1 if miss["sku"] else miss["packs"])'),
    ("the old system keeps its minus", "ledger-service/ledger_service/meal_books/book.py",
     'cents = -row["cents"] if row["kind"] == "old" else row["cents"]', 'cents = row["cents"]'),
    ("a quote is booked as money", "ledger-service/ledger_service/meal_books/book.py", "AND kind != 'quote' ", ""),
]
