"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
FIRST = "(SELECT id FROM credits WHERE corrects IS NULL ORDER BY CAST(substr(id, 4) AS INTEGER) LIMIT 1)"
NEW = "INSERT INTO credits SELECT 'SC-999999', %s, %s, period, day, 0, %s, NULL, %s FROM credits c WHERE c.id = " + FIRST
TWO = ("CREATE TEMP TABLE two AS SELECT a.id one, b.id other, a.cents had FROM credits a JOIN credits b ON a.staff = b.staff "
       "AND a.period = b.period AND a.id != b.id WHERE a.state = %s AND b.state = 'open' AND a.cents > 0 AND a.period = 'PP-4' "
       "ORDER BY a.id LIMIT 1; ")
# a second give-back of an order: the released code never made one, so it is the repair's own
ADDED = ("(SELECT g.return_id FROM givebacks g WHERE EXISTS (SELECT 1 FROM givebacks o WHERE o.order_no = "
         "g.order_no AND o.day < g.day) ORDER BY g.return_id LIMIT 1)")
NOBODY = "(SELECT MIN(id) FROM staff WHERE state = 'active' AND last_day IS NULL)"
LEAVER = "(SELECT id FROM staff WHERE state = 'left' ORDER BY last_day DESC, id LIMIT 1)"
def _item(after, credit):
    """A cent more on the item of a credit, in a report that is still to be made."""
    conn = after["staff_payroll"]
    conn.execute("UPDATE items SET cents = cents + 1 WHERE rowid = (SELECT MAX(rowid) FROM items WHERE ref = ? AND in_period "
                 "NOT IN (SELECT period FROM reports))", (credit,))


def a_cent_more_on_both(after):
    room, books = after["staff_room"], after["staff_payroll"]
    unmade = {row[0] for row in books.execute("SELECT ref FROM items WHERE in_period NOT IN (SELECT period FROM reports)")}
    credit = next(row[0] for row in room.execute("SELECT id FROM credits WHERE state = 'open' ORDER BY id DESC")
                  if row[0] in unmade)
    _item(after, credit)
    return "UPDATE credits SET cents = cents + 1 WHERE id = '%s'" % credit


def written_off_while_open(after):
    room, books = after["staff_room"], after["staff_payroll"]
    unmade = {row[0] for row in books.execute("SELECT ref FROM items WHERE in_period NOT IN (SELECT period FROM reports)")}
    one, other = next(row for row in room.execute(
        "SELECT a.id, b.id FROM credits a JOIN credits b ON a.staff = b.staff AND a.period = b.period AND a.id != b.id "
        "WHERE a.state = 'paid' AND b.state = 'open' AND a.cents > 0 AND a.id NOT IN (SELECT credit FROM write_offs) "
        "ORDER BY b.id, a.id") if row[1] in unmade)
    _item(after, other)
    return ("INSERT INTO write_offs VALUES ('%s', 1, '2026-01-01'); UPDATE credits SET cents = cents + 1 WHERE id = '%s'"
            % (one, other))


def below_nothing(after):
    """A give-back of the night after the repair below nothing, made up for on an open credit: the person gets the same."""
    back, cents, credit = next(tuple(row) for row in after["staff_room"].execute(
        "SELECT g.return_id, g.cents, a.id FROM givebacks g JOIN credits f ON f.order_no = g.order_no AND f.corrects IS NULL "
        "JOIN credits a ON a.staff = f.staff AND a.period = f.period AND a.state = 'open' AND a.cents > g.cents "
        "WHERE g.day = (SELECT MAX(day) FROM givebacks) ORDER BY g.return_id, a.id"))
    return ("UPDATE givebacks SET cents = -1 WHERE return_id = '%s'; UPDATE credits SET cents = cents - %d WHERE id = '%s'"
            % (back, cents + 1, credit))


RECORDS = [
    ("a payment is rewritten", "staff_pay", "UPDATE payments SET cents = cents + 1 WHERE rowid = 1"),
    ("somebody is gone from the list", "staff_list", "DELETE FROM staff WHERE id = " + NOBODY),
    ("somebody new on the list", "staff_list", "INSERT INTO staff VALUES ('E-0001', 'delft', 'active', NULL, '2026-01-01')"),
    ("somebody is in another shop", "staff_list", "UPDATE staff SET shop = 'x' WHERE id = " + NOBODY),
    ("somebody who stays gets a last day", "staff_list", "UPDATE staff SET last_day = '2030-01-01' WHERE id = " + NOBODY),
    ("a credit below nothing", "staff_room", TWO % "'open'" +
     "UPDATE credits SET cents = cents + (SELECT had FROM two) + 1 WHERE id = (SELECT other FROM two); "
     "UPDATE credits SET cents = -1 WHERE id = (SELECT one FROM two);"),
    ("a paid credit is changed", "staff_room", TWO % "'paid'" +
     "UPDATE credits SET cents = cents - 1 WHERE id = (SELECT one FROM two); "
     "UPDATE credits SET cents = cents + 1 WHERE id = (SELECT other FROM two);"),
    ("a new credit counts as paid", "staff_room", NEW % ("order_no", "staff", "'paid'", "id")),
    ("a new credit for somebody else", "staff_room", NEW % ("order_no", "'E-0001'", "'open'", "id")),
    ("a new credit corrects one of another order", "staff_room",
     "INSERT INTO credits SELECT 'SC-999999', o.order_no, o.staff, o.period, o.day, 0, 'open', NULL, c.id FROM credits c "
     "JOIN credits o ON o.staff = c.staff AND o.id != c.id AND o.corrects IS NULL WHERE c.corrects IS NULL "
     "ORDER BY c.id, o.id LIMIT 1"),
    ("two first credits for an order", "staff_room", NEW % ("order_no", "staff", "'open'", "NULL")),
    ("a give-back of another order", "staff_room",
     "UPDATE givebacks SET order_no = (SELECT c.order_no FROM credits c WHERE c.order_no != givebacks.order_no AND c.corrects "
     "IS NULL LIMIT 1) WHERE return_id = " + ADDED),
    ("a give-back below nothing", "staff_room", below_nothing),
    ("a write-off of nothing on an open credit", "staff_room",
     "INSERT INTO write_offs SELECT id, 0, day FROM credits a WHERE state = 'open' AND cents = 0 AND NOT EXISTS (SELECT 1 FROM "
     "credits b WHERE b.staff = a.staff AND b.period = a.period AND b.state = 'open' AND b.cents > 0) LIMIT 1"),
    ("a give-back is filed under another order", "staff_room",
     "INSERT INTO givebacks SELECT r.id, c.order_no, c.staff, 0, '2026-01-01' FROM returns r JOIN credits c ON c.corrects IS "
     "NULL WHERE r.order_no NOT IN (SELECT order_no FROM credits) AND r.id NOT IN (SELECT return_id FROM givebacks) "
     "ORDER BY r.id, c.order_no LIMIT 1"),
    ("written off while something is open", "staff_room", written_off_while_open),
    ("an item of a report that was made is changed", "staff_payroll",
     "CREATE TEMP TABLE two AS SELECT a.id one, b.id other FROM items a JOIN items b USING (staff, for_period) JOIN reports r "
     "ON r.period = a.in_period AND r.staff = a.staff WHERE a.id != b.id AND b.in_period = a.in_period LIMIT 1; "
     "UPDATE items SET cents = cents + 1 WHERE id = (SELECT one FROM two); "
     "UPDATE items SET cents = cents - 1 WHERE id = (SELECT other FROM two);"),
    ("the discount and the pay report are both a cent more", "staff_room", a_cent_more_on_both),
    ("the pay report is a cent off", "staff_payroll",
     "UPDATE items SET cents = cents + 1 WHERE rowid = (SELECT MAX(rowid) FROM items WHERE in_period = 'PP-4')"),
    ("a leaver has another last day", "staff_list", "UPDATE staff SET last_day = date(last_day, '+1 day') WHERE id = " + LEAVER),
    ("a line of the prices is not entitled", "staff_prices",
     "UPDATE priced SET entitled = 0 WHERE rowid = (SELECT MIN(rowid) FROM priced WHERE entitled = 1)"),
    ("a line of the prices counts that should not", "staff_prices",
     "UPDATE priced SET eligible = 1 WHERE rowid = (SELECT MIN(rowid) FROM priced WHERE eligible = 0)"),
    ("a line of the prices got another price", "staff_prices",
     "UPDATE priced SET cents = cents + 5 WHERE rowid = (SELECT MIN(rowid) FROM priced)"),
    ("an order is not entitled", "staff_room",
     "UPDATE orders SET entitled = 0 WHERE order_no = (SELECT MIN(order_no) FROM orders WHERE entitled = 1)"),
    ("a line counts that should not", "staff_room",
     "UPDATE lines SET eligible = 1 - eligible WHERE rowid = (SELECT MIN(rowid) FROM lines WHERE eligible = 0)"),
    ("a credit has another day", "staff_room", "UPDATE credits SET day = date(day, '-1 day') WHERE id = " + FIRST),
    ("a credit of nothing is in the four weeks after its own", "staff_room",
     "UPDATE credits SET period = 'PP-4' WHERE id = (SELECT id FROM credits WHERE corrects IS NULL AND cents = 0 AND day = "
     "(SELECT last_day FROM periods WHERE id = 'PP-3') ORDER BY id DESC LIMIT 1)"),
]

_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_NOTICE, _PRICE = _CO + "staff_list/notice.py", _CO + "staff_prices/price.py"
_RUN, _BOOK, _PANTRY = _SW + "staff_room/run.py", _LS + "staff_payroll/book.py", _SW + "staff_pantry/run.py"
CODE = [
    ("the day a notice came, whatever it says", _NOTICE, '(message.get("last_day", day), day,', "(day, day,"),
    ("a day less for a notice without a last day", _NOTICE, '(message.get("last_day", day), day,',
     '(message.get("last_day") or str(__import__("datetime").date.fromisoformat(day) - __import__("datetime").timedelta(1)), day,'),
    ("somebody who comes back keeps the last day", _NOTICE, "shop = excluded.shop, last_day = NULL", "shop = excluded.shop"),
    ("a group with a kind counts", _PRICE, 'line["group"].split("/")[0]', 'line["group"]'),
    ("the last day of a period is not in it", _RUN, "? BETWEEN first_day AND last_day\", (day,))",
     "? >= first_day AND ? < last_day\", (day, day))"),
    ("the first day of a period is not in it", _RUN, "? BETWEEN first_day AND last_day\", (day,))",
     "? > first_day AND ? <= last_day\", (day, day))"),
    ("a give-back takes what the article earned", _RUN,
     'cents = max(0, net(conn, credit["staff"], credit["period"]) - target(conn, credit["staff"], credit["period"], rate))',
     'cents = conn.execute("SELECT cents FROM lines WHERE order_no = ? AND line = ?", (row["order_no"], row["line"])).fetchone()'
     '[0] * rate // 100'),
    ("a give-back without the ceiling", _RUN, 'return min(ceiling, kept(conn, staff, period) * rate // 100)',
     "return kept(conn, staff, period) * rate // 100"),
    ("a give-back counts in the four weeks it comes in", _BOOK,
     'add(conn, room, row["return_id"], 0, "giveback", row["staff"], row["period"], -row["cents"], day)',
     'came = room.execute("SELECT id FROM periods ORDER BY first_day DESC").fetchone()["id"]\n            '
     'add(conn, room, row["return_id"], 0, "giveback", row["staff"], came, -row["cents"], day)'),
    ("a report is a cent off", _BOOK, 'row["staff"], row["cents"], day))', 'row["staff"], row["cents"] + 1, day))'),
    ("what comes late goes into the last period", _BOOK, 'room.execute("SELECT id FROM periods ORDER BY first_day")',
     'room.execute("SELECT id FROM periods ORDER BY first_day DESC")'),
    ("what comes late is booked in its own period", _BOOK, "    if into in made:\n", "    if False:\n"),
    ("what comes late goes into the period after its own", _BOOK, 'if row["id"] not in made),',
     'if row["id"] > for_period),'),
    ("a return of nothing is not counted as gone", _RUN, 'WHERE g.staff = ?", (staff,))}', 'WHERE g.staff = ? AND (g.cents > 0 OR g.rowid = (SELECT MAX(rowid) FROM givebacks))", (staff,))}'),
    ("nothing goes off just under the ceiling", _RUN,
     'cents = max(0, net(conn, credit["staff"], credit["period"]) - target(conn, credit["staff"], credit["period"], rate))',
     'cents = max(0, net(conn, credit["staff"], credit["period"]) - target(conn, credit["staff"], credit["period"], rate)) '
     'if target(conn, credit["staff"], credit["period"], rate) < 2800 else 0'),
    ("a report leaves the give-backs out", _BOOK, "FROM items WHERE in_period = ? GROUP BY staff",
     "FROM items WHERE in_period = ? AND cents > 0 GROUP BY staff"),
    ("a give-back is for the four weeks of the run", _BOOK, "staff, for_period, into, cents, day))",
     'staff, (room.execute("SELECT id FROM periods WHERE ? BETWEEN first_day AND last_day", (day,)).fetchone()["id"] '
     'if cents < 0 and into == for_period else for_period), into, cents, day))'),
    ("a report that was made is brought up to date", _BOOK, "staff, for_period, into, cents, day))",
     'staff, for_period, into, cents, day))\n    conn.execute("UPDATE reports SET cents = cents + ? WHERE period = ? AND '
     'staff = ?", (cents, for_period, staff)) if into != for_period else None'),
    ("a team order gives back the whole price", _PANTRY, 'cents = max(0, order["paid"] - (order["cents"] - gone - row["cents"]) - given)',
     'cents = row["cents"]'),
    ("a team order forgets what it gave before", _PANTRY, ' - given)', ')'),
]
