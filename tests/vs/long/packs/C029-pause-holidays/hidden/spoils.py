"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
import datetime as dt

TODAY = "(SELECT MAX(booked) FROM entries)"
SCREEN_PAUSE = "(SELECT id FROM pauses WHERE changed = made || substr(changed, 11) ORDER BY id LIMIT 1)"
PLAIN = "(SELECT id FROM pauses WHERE substr(changed, 1, 10) = made ORDER BY id DESC LIMIT 1)"
FIRST_ORDER = "(SELECT id FROM orders WHERE state = 'delivered' ORDER BY day, id LIMIT 1)"
DUE = "(SELECT id FROM vouchers WHERE who = 'put-right' ORDER BY id LIMIT 1)"
BY_HAND = "(SELECT id FROM vouchers WHERE who != 'put-right' ORDER BY id LIMIT 1)"
CREDITED = "(SELECT charge FROM credits WHERE who = 'put-right' ORDER BY charge LIMIT 1)"
COLLECTED = ("(SELECT id FROM charges WHERE state = 'collected' AND id NOT IN (SELECT charge FROM credits) "
             "ORDER BY week, id LIMIT 1)")
OPEN_CHARGE = "(SELECT id FROM charges WHERE state = 'open' ORDER BY id LIMIT 1)"
DROPPED = "(SELECT id FROM charges WHERE state = 'dropped' ORDER BY id LIMIT 1)"
NEW_BACK = "(SELECT id FROM entries WHERE kind = 'back' ORDER BY id DESC LIMIT 1)"
OLD_FEE = "(SELECT id FROM entries WHERE kind = 'fee' ORDER BY id LIMIT 1)"


def scene():
    return __import__("helpers").CASE.scene


def screen(stores):
    """The pauses that came from the new screen."""
    return [line.split(",")[0] for line in scene().sheets["screen"].split("\n")[1:] if line]


def away_ahead(stores, weekly=False):
    """(customer, day) of a delivery that is to come and falls in a pause. weekly: (customer, the Monday of its week)."""
    today = dt.date.fromisoformat(scene().day(0))
    on = dict(tuple(row) for row in stores["pause_orders"].execute("SELECT customer, weekday FROM standing"))
    for _, customer, first, last in (line.split(",") for line in scene().sheets["truth"].split("\n")[1:] if line):
        for ahead in range(1, 29):
            day = today + dt.timedelta(days=ahead)
            monday = day - dt.timedelta(days=day.weekday())
            if day.weekday() == on[customer] and first <= day.isoformat() <= last and (not weekly or monday > today):
                return customer, (monday if weekly else day).isoformat()
    raise SystemExit("nobody is away ahead")


def basket_while_away(stores):
    """The hall keeps the whole basket of somebody for a day in a pause of his."""
    customer, day = away_ahead(stores)
    lines = stores["pause_orders"].execute("SELECT sku, qty FROM basket WHERE customer = ?", (customer,)).fetchall()
    return "INSERT INTO holds VALUES %s" % ", ".join("('%s', '%s', '%s', %d)" % (customer, day, sku, qty) for sku, qty in lines)


def only_the_state(stores):
    """The charge that was given back loses its credit, and the books lose the entry of that, so that only the fees are off."""
    charge, = stores["pause_fees"].execute(CREDITED[1:-1]).fetchone()
    stores["pause_books"].execute("DELETE FROM entries WHERE kind = 'back' AND ref = ?", (charge,))
    return "DELETE FROM credits WHERE charge = '%s'" % charge


RECORDS = [
    ("a pause nobody asked for", "pause_requests",
     "INSERT INTO pauses SELECT 'PS-9', customer, first_day, last_day, 'off', made, changed FROM pauses LIMIT 1"),
    ("a pause is gone", "pause_requests", "DELETE FROM pauses WHERE id = " + PLAIN),
    ("a pause has another first day", "pause_requests", "UPDATE pauses SET first_day = '2020-01-01' WHERE id = " + PLAIN),
    ("a pause of the old screen is shortened", "pause_requests",
     lambda stores: "UPDATE pauses SET last_day = '2020-01-01' WHERE id = (SELECT id FROM pauses WHERE id NOT IN (%s) "
                    "ORDER BY id LIMIT 1)" % ",".join("'%s'" % pause for pause in screen(stores))),
    ("a pause of the new screen keeps its day", "pause_requests",
     lambda stores: "UPDATE pauses SET last_day = date(last_day, '+1 day') WHERE id = '%s'" % screen(stores)[0]),
    ("a pause of the new screen is called off", "pause_requests",
     lambda stores: "UPDATE pauses SET state = 'off' WHERE id = '%s'" % screen(stores)[0]),
    ("an order is gone", "pause_orders", "DELETE FROM orders WHERE id = " + FIRST_ORDER),
    ("an order is driven later", "pause_orders",
     "INSERT INTO orders SELECT 'SO-9', customer, day, 'made', made FROM orders WHERE id = " + FIRST_ORDER),
    ("an order for today that nobody is owed", "pause_orders",
     lambda stores: "INSERT INTO orders SELECT 'SO-8', customer, '%s', 'made', '2026-01-01' FROM standing WHERE customer NOT IN "
                    "(SELECT customer FROM vouchers) AND customer NOT IN (SELECT customer FROM orders WHERE day >= '%s') "
                    "ORDER BY customer LIMIT 1" % (scene().day(0), scene().day(0))),
    ("a voucher and an order for the same box", "pause_orders",
     lambda stores: "INSERT INTO orders SELECT 'SO-7', customer, day, 'made', day FROM vouchers WHERE who = 'put-right' AND "
                    "day = '%s' ORDER BY id LIMIT 1" % scene().day(0)),
    ("an old order is dropped", "pause_orders", "UPDATE orders SET state = 'dropped' WHERE id = " + FIRST_ORDER),
    ("a voucher of the desk is changed", "pause_orders", "UPDATE vouchers SET cents = 1 WHERE id = " + BY_HAND),
    ("somebody who was missed gets none", "pause_orders", "DELETE FROM vouchers WHERE id = " + DUE),
    ("a voucher is worth less", "pause_orders", "UPDATE vouchers SET cents = 1 WHERE id = " + DUE),
    ("a charge has another amount", "pause_fees", "UPDATE charges SET cents = 1 WHERE id = " + COLLECTED),
    ("a fee after the fact", "pause_fees",
     "INSERT INTO charges SELECT 'KF-9', customer, '2020-01-06', cents, 'open', made FROM charges WHERE id = " + COLLECTED),
    ("a week ahead is charged for somebody who is away then", "pause_fees",
     lambda stores: "INSERT INTO charges VALUES ('KF-9', '%s', '%s', 175, 'open', '2026-01-01')" % away_ahead(stores, True)),
    ("a credit is gone", "pause_fees",
     "DELETE FROM credits WHERE who != 'put-right' AND charge = (SELECT MIN(charge) FROM credits WHERE who != 'put-right')"),
    ("a credit of another amount", "pause_fees", "UPDATE credits SET cents = 1 WHERE charge = " + CREDITED),
    ("a dropped charge is paid back too", "pause_fees",
     "INSERT INTO credits SELECT id, cents, made, 'x' FROM charges WHERE id = " + DROPPED),
    ("a fee that was right is given back", "pause_fees",
     "INSERT INTO credits SELECT id, cents, made, 'x' FROM charges WHERE id = " + COLLECTED),
    ("a fee that should be free stays", "pause_fees", only_the_state),
    ("a kept hour of a day that is over is gone", "pause_hours", "DELETE FROM kept WHERE id = (SELECT id FROM kept ORDER BY day, id LIMIT 1)"),
    ("a kept hour is wrong", "pause_hours",
     "UPDATE kept SET state = CASE state WHEN 'held' THEN 'free' ELSE 'held' END WHERE id = (SELECT MAX(id) FROM kept)"),
    ("a kept hour of the week to come is gone", "pause_hours",
     "DELETE FROM kept WHERE id = (SELECT id FROM kept ORDER BY day DESC, id LIMIT 1) OR day = (SELECT date(MAX(day), '-10 day') FROM kept)"),
    ("goods of a day that is over are gone", "pause_stock",
     "DELETE FROM holds WHERE day = (SELECT MIN(day) FROM holds)"),
    ("goods are held for somebody who is away", "pause_stock", basket_while_away),
    ("goods are not what is in the basket", "pause_stock",
     "UPDATE holds SET qty = 9 WHERE rowid = (SELECT rowid FROM holds ORDER BY day DESC LIMIT 1)"),
    ("goods are not held", "pause_stock",
     lambda stores: "DELETE FROM holds WHERE day = date('%s', '+3 day')" % scene().day(0)),
    ("an entry of the shops is changed", "pause_books", "UPDATE entries SET cents = 1 WHERE id = " + OLD_FEE),
    ("an entry of a carrier is changed", "pause_carriers",
     "UPDATE entries SET day = '2020-01-01' WHERE id = (SELECT MIN(id) FROM entries)"),
    ("a fee that went back stays out of the books", "pause_books", "DELETE FROM entries WHERE id = " + NEW_BACK),
    ("it is booked in a week that has gone", "pause_books", "UPDATE entries SET day = '2020-01-06' WHERE id = " + NEW_BACK),
    ("it is booked with another amount", "pause_books", "UPDATE entries SET cents = cents + 1 WHERE id = " + NEW_BACK),
    ("an entry of another kind", "pause_books",
     "INSERT INTO entries SELECT 'PB-9', shop, 'extra', ref, customer, cents, " + TODAY + ", " + TODAY + " FROM entries "
     "WHERE id = " + NEW_BACK),
    ("a fee that went back is booked twice", "pause_books",
     "INSERT INTO entries SELECT 'PB-9', shop, kind, ref, customer, cents, " + TODAY + ", " + TODAY + " FROM entries "
     "WHERE kind = 'back' ORDER BY id DESC LIMIT 1"),
]

REQ = "checkout-api/checkout_api/pause_requests/run.py"
ORD = "checkout-api/checkout_api/pause_orders/run.py"
FEE = "settlement-worker/settlement_worker/pause_fees/run.py"
HOUR = "settlement-worker/settlement_worker/pause_hours/run.py"
STOCK = "settlement-worker/settlement_worker/pause_stock/run.py"
BOOK = "ledger-service/ledger_service/pause_books/book.py"
CARR = "ledger-service/ledger_service/pause_carriers/book.py"
ONE = 'and (row["id"], "back") not in have:'
SAME = 'if (row["id"], kind) not in have:'

CODE = [
    ('only one version of the app is taken for the new one', REQ,
     'major.isdigit() and int(major) >= 3',
     'row["app"].startswith("3.0")'),
    ('a pause of one day is not moved back', REQ,
     'return before(row["until"]) if major.isdigit() and int(major) >= 3 else row["until"]',
     'new = major.isdigit() and int(major) >= 3 and before(row["until"]) > row["from_day"]\n    return before(row["until"]) if new else row["until"]'),
    ('home early keeps a day too many', REQ,
     'last = min(found["last_day"], before(row["from_day"]))',
     'last = min(found["last_day"], row["from_day"])'),
    ('calling off does nothing', REQ,
     "SET state = 'off', changed = ? WHERE",
     'SET changed = ? WHERE'),
    ('no new order for tomorrow', ORD,
     '        if order is None:\n',
     '        if order is None and target == plus(today, 1):\n            continue\n        if order is None:\n'),
    ('a dropped order is made again two days ahead only', ORD,
     '        elif order["state"] == "dropped":\n',
     '        elif order["state"] == "dropped" and target == plus(today, AHEAD):\n'),
    ('a second order instead of the dropped one', ORD,
     '            conn.execute("UPDATE orders SET state = \'made\' WHERE id = ?", (order["id"],))\n',
     '            conn.execute("INSERT INTO orders VALUES (?, ?, ?, \'made\', ?)", (order["id"] + "-2", row["customer"], target, today))\n'),
    ('who has a Tuesday is not charged', FEE,
     'if row["customer"] in have or free(pauses, row, week):',
     'if row["customer"] in have or free(pauses, row, week) or row["weekday"] == 1:'),
    ('an open charge is not dropped', FEE,
     '        if row["state"] == "open":\n',
     '        if row["state"] == "open":\n            continue\n'),
    ('less is credited than was taken', FEE,
     '(row["id"], row["cents"], day, who)',
     '(row["id"], row["cents"] - 1, day, who)'),
    ('an hour that was freed is never held again', HOUR,
     '        put(conn, row, "free" if away(pauses, row["customer"], row["day"]) else "held", today)',
     '        if away(pauses, row["customer"], row["day"]):\n            put(conn, row, "free", today)'),
    ('goods are held on the day itself for who is away', STOCK,
     'and not away(pauses, person["customer"], day):',
     'and (not away(pauses, person["customer"], day) or ahead == 0):'),
    ('milk is left out', STOCK,
     'FROM basket WHERE customer = ?", (customer,))}',
     'FROM basket WHERE customer = ? AND sku != \'milk\'", (customer,))}'),
    ('a dropped fee is not booked back', BOOK,
     'if (row["state"] == "dropped" or row["id"] in credited) and',
     'if row["id"] in credited and'),
    ('one back per customer and price', BOOK, ONE,
     ONE[:-1] + ' and not conn.execute("SELECT 1 FROM entries WHERE kind = \'back\' AND customer = ? AND cents = ?", '
     '(row["customer"], -row["cents"])).fetchone():'),
    ('no second back on a later night', BOOK, ONE,
     ONE[:-1] + ' and not conn.execute("SELECT 1 FROM entries WHERE kind = \'back\' AND customer = ? AND booked < ?", '
     '(row["customer"], today)).fetchone():'),
    ('one back per customer and night', BOOK, ONE,
     ONE[:-1] + ' and not conn.execute("SELECT 1 FROM entries WHERE kind = \'back\' AND customer = ? AND booked = ?", '
     '(row["customer"], today)).fetchone():'),
    ('what went back is booked on every run', BOOK, ONE, ':'),
    ('a carrier gets no entry for a dropped fee', CARR,
     'if row["state"] == "dropped" or row["id"] in credited:',
     'if row["id"] in credited:'),
    ('a carrier pays one back a night per customer', CARR, SAME,
     'if (row["id"], kind) not in have and not (kind == "back" and conn.execute("SELECT 1 FROM entries WHERE ref IN (%s) AND "'
     ' "kind = \'back\' AND booked = ?" % ",".join("\'%s\'" % r[0] for r in fees.execute("SELECT id FROM charges WHERE customer = ?", '
     '(row["customer"],))), (today,)).fetchone()):'),
    ('what a carrier gets back is booked on every run', CARR, SAME, 'if (row["id"], kind) not in have or kind == "back":'),
]
