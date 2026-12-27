"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_OLD = "(SELECT MIN(id) FROM parcels)"

RECORDS = [
    ("a parcel that was in no wrong has another price", "locker_codes", "UPDATE parcels SET cents = cents + 1 WHERE id = " + _OLD),
    ("a push is gone", "locker_codes", "DELETE FROM pushes WHERE rowid = (SELECT MIN(rowid) FROM pushes)"),
    ("a wall is told a time of its own", "locker_codes",
     "INSERT INTO pushes SELECT 'PS-999999', id, wall, '2026-01-01T00:00:00Z', until FROM parcels WHERE id = " + _OLD),
    ("a wall of the second supplier is not told again", "locker_codes",
     "DELETE FROM pushes WHERE rowid = (SELECT MAX(s.rowid) FROM pushes s JOIN parcels c ON c.id = s.parcel WHERE c.wall LIKE "
     "'B-%' AND c.state = 'waiting')"),
    ("an entry a shop has on paper is rewritten", "locker_books",
     "UPDATE entries SET order_no = 'x' WHERE id = (SELECT id FROM entries ORDER BY day, id LIMIT 1)"),
    ("what support paid back is rewritten", "locker_returns", "UPDATE repayments SET day = '2026-01-01' WHERE who != 'put-right'"),
    ("a return has other goods", "locker_returns",
     "UPDATE returns SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM returns WHERE state = 'open')"),
    ("a repayment of nothing", "locker_returns",
     "INSERT INTO repayments SELECT id, 0, day, 'x' FROM returns WHERE state = 'sent' AND id NOT IN (SELECT ret FROM "
     "repayments) ORDER BY id LIMIT 1"),
    ("an order pays a cent too much", "locker_returns",
     "UPDATE returns SET fee_cents = fee_cents + 1 WHERE id = (SELECT MIN(id) FROM returns WHERE state = 'open')"),
    ("a fee is a cent too high", "locker_fees",
     "UPDATE fees SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'open')"),
    ("a fee gets another day", "locker_fees",
     "UPDATE fees SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'open')"),
    ("a fee counts as collected before the debit", "locker_fees",
     "UPDATE fees SET state = 'collected' WHERE id = (SELECT MIN(id) FROM fees WHERE state = 'open')"),
    ("what the repair pays back for a fee is a cent more", "locker_fees",
     "UPDATE repayments SET cents = cents + 1 WHERE fee = (SELECT MIN(fee) FROM repayments WHERE who = 'put-right')"),
    ("a repayment for a fee there is not", "locker_fees",
     "INSERT INTO repayments VALUES ('SF-999999', 0, '2026-01-01', 'x')"),
    ("a shop pays a cent too much", "locker_books",
     "UPDATE entries SET cents = cents - 1 WHERE id = (SELECT id FROM entries ORDER BY day DESC, id DESC LIMIT 1)"),
    ("a correction goes to no shop", "locker_books",
     "INSERT INTO entries SELECT 'LE-999999', 'x', 'correction', NULL, ref, order_no, 0, (SELECT MAX(day) FROM entries), id "
     "FROM entries ORDER BY day, id LIMIT 1"),

]

_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
CODE = [
    ("a wall that gets a parcel is told the time of the store", _CO + "locker_codes/push.py",
     'until = wall_time(conn, parcel["wall"], parcel["until"])', 'until = parcel["until"]'),
    ("a wall that gets a longer time is told the time of the store", _CO + "locker_extend/extend.py",
     'told = codes_push.wall_time(conn, row["wall"], until)', 'told = until'),
    ("the whole order is done at one door", _CO + "locker_codes/events.py", "AND box = ? AND", "AND ? IS NOT NULL AND"),
    ("a door marks what still waits of the order too", _CO + "locker_codes/events.py",
     "AND box = ? AND state = 'waiting'", "AND (box = ? OR state = 'waiting')"),
    ("a box ends when the first of the order was opened", _CO + "locker_codes/events.py",
     '(message["at"], message["order"], message["box"]))', '(conn.execute("SELECT MIN(at) FROM opens WHERE order_no = ?", '
     '(message["order"],)).fetchone()[0], message["order"], message["box"]))'),
    ("the round takes what ends today", _CO + "locker_codes/expire.py", '(day + "T00:00:00Z",)', '(day + "T24:00:00Z",)'),
    ("the round leaves what ran out yesterday", _CO + "locker_codes/expire.py", '(day + "T00:00:00Z",)',
     '(day + "T00:00:00Z" if False else "2000-01-01T00:00:00Z",)'),
    ("each box pays the fee", _SW + "locker_returns/run.py", 'if row["early"] or charged else', 'if row["early"] else'),
    ("the days go on from the first box", _SW + "locker_fees/run.py",
     '(parcel, wall, box)).fetchone()[0]', '(parcel, wall, box)).fetchone() and conn.execute(\n'
     '        "SELECT MIN(at) FROM puts WHERE parcel = ?", (parcel,)).fetchone()[0]'),
    ("a return that is called off costs nothing extra but is not given back", _LS + "locker_books/book.py",
     'cents = -conn.execute(', 'cents = 0 * conn.execute('),
    ("a message sent again is not billed", _LS + "locker_rent/count.py", "COUNT(*) AS many", "COUNT(DISTINCT seq) AS many"),
    ("a reminder counts from the last scan", _CO + "locker_reminders/remind.py", "MIN(at) AS first", "MAX(at) AS first"),
]
