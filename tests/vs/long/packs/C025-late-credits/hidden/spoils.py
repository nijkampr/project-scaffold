"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_NEW_CREDIT = "(SELECT id FROM credits WHERE who = 'c025' ORDER BY id LIMIT 1)"
_NEW_CHARGE = "(SELECT MAX(id) FROM charges)"
_ENTRY = "(SELECT MIN(id) FROM entries)"

RECORDS = [
    ("a window of a drop there is not", "wait_windows",
     "INSERT INTO windows SELECT 'DL-9', day, starts, ends, msg FROM windows LIMIT 1"),
    ("the minutes of a late delivery are off", "wait_charges",
     "UPDATE lates SET minutes = minutes + 1 WHERE drop_id = (SELECT MIN(drop_id) FROM lates)"),
    ("a new credit counts as sent", "wait_credits", "UPDATE credits SET state = 'sent' WHERE id = " + _NEW_CREDIT),
    ("a credit for an order there is not", "wait_credits",
     "INSERT INTO credits SELECT 'WC-9', drop_id, 'TD0', shop, day, 500, 'open', '2099-01-01', NULL, 'c025' FROM credits "
     "LIMIT 1"),
    ("a credit that was missing is left out", "wait_credits", "DELETE FROM credits WHERE id = " + _NEW_CREDIT),
    ("a charge that was missing is left out", "wait_charges", "DELETE FROM charges WHERE id = " + _NEW_CHARGE),
    ("an entry dated back", "wait_books",
     "INSERT INTO entries SELECT 'WE-9', account, 'correction', ref, 0, '2000-01-01', id FROM entries WHERE id = " + _ENTRY),
    ("an account with a cent too much", "wait_books",
     "INSERT INTO entries SELECT 'WE-9', account, 'correction', ref, 1, '2099-01-01', id FROM entries WHERE id = " + _ENTRY),
    ("an entry that was booked is moved to another day", "wait_books",
     "UPDATE entries SET day = '2099-01-01' WHERE id = " + _ENTRY),
    ("a new charge counts as invoiced", "wait_charges", "UPDATE charges SET state = 'invoiced' WHERE id = " + _NEW_CHARGE),
    ("when a van left is rewritten", "wait_charges",
     "UPDATE gate SET went = '2026-01-01T00:00:00Z' WHERE rowid = (SELECT MIN(rowid) FROM gate)"),
    ("a point credit of a night that was in time is left", "wait_points",
     "UPDATE credits SET state = 'open' WHERE state = 'dropped'"),
    ("a point credit that was owed is dropped", "wait_points",
     "UPDATE credits SET state = 'dropped' WHERE id = (SELECT MIN(id) FROM credits)"),
]

_TAKEN = "checkout-api/checkout_api/wait_arrivals/take.py"
_HOURS = "checkout-api/checkout_api/wait_windows/take.py"
_RUN = "settlement-worker/settlement_worker/wait_credits/run.py"
_CHARGE = "settlement-worker/settlement_worker/wait_charges/run.py"
_POINTS = "settlement-worker/settlement_worker/wait_points/run.py"
_BOOK = "ledger-service/ledger_service/wait_books/book.py"
_SAME = 'WHERE order_no = ? AND day = ?", (row["order_no"], row["day"]))'
_LATE = 'return int((dt.datetime.fromisoformat(row["arrived"][:19]) - end).total_seconds()) // 60'

CODE = [
    ("only a tap that was kept long is set back", _TAKEN, 'seconds=message.get("held", 0)',
     'seconds=message.get("held", 0) if message.get("held", 0) > 600 else 0'),
    ("the last tap counts", _TAKEN, "INSERT OR IGNORE INTO arrivals", "INSERT OR REPLACE INTO arrivals"),
    ("only the first warning is left out", _HOURS, 'if message["by"] == "delay":',
     'if message["by"] == "delay" and conn.execute("SELECT COUNT(*) FROM messages WHERE by = \'delay\'").fetchone()[0] == 1:'),
    ("only the planner counts", _HOURS, 'if message["by"] == "delay":', 'if message["by"] != "planner":'),
    ("only the last windows of the night end the next day", _RUN, 'if row["ends"] <= row["starts"]:',
     'if row["starts"] >= "23:30":'),
    ("a van of the next day is early", _RUN, _LATE,
     'return (int((dt.datetime.fromisoformat(row["arrived"][:19]) - end).total_seconds()) // 60 + 720) % 1440 - 720'),
    ("the van that is measured later gets its own", _RUN, _SAME,
     'WHERE drop_id = ? OR (order_no = ? AND day = ? AND (made_on = ? OR who != \'run\'))", '
     '(row["drop_id"], row["order_no"], row["day"], day))'),
    ("a standing order earns one for good", _RUN, _SAME, 'WHERE order_no = ?", (row["order_no"],))'),
    ("what support gave is not seen", _RUN, _SAME,
     'WHERE order_no = ? AND day = ? AND who = \'run\'", (row["order_no"], row["day"]))'),
    ("when the van came is not looked at", _CHARGE, 'ready = max(ready, moment(came["came"]))', "pass"),
    ("without an in nothing was held", _CHARGE, "    if came is not None:\n",
     "    if came is None:\n        return 0\n    if came is not None:\n"),
    ("a change upwards only", _BOOK, 'elif have["cents"] != cents:', 'elif have["cents"] > cents:'),
    ("the first entry is rewritten", _BOOK,
     'made.append(store.add(conn, row["account"], "correction", row["ref"], cents, day, have["first"]))',
     'conn.execute("UPDATE entries SET cents = cents + ? WHERE id = ?", (cents, have["first"]))\n'
     '                made.append(have["first"])'),
    ("what the accountant settled is booked again", _BOOK,
     '"AND ref NOT IN (SELECT ref FROM entries WHERE kind = \'hand\') ORDER BY seq"', '"ORDER BY seq"'),
    ("the points keep their midnight", _POINTS, 'if row["ends"] <= row["starts"]:', "if False:"),
]
