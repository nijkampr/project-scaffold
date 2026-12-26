"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
import helpers

TODAY = "(SELECT MAX(made_on) FROM settlements)"


def rows(conn, sql):
    return [tuple(r) for r in conn.execute(sql)]


def faults_of(stores):
    """{line: its faults}, from the stores after the repair, where the readings have no tray in them any more."""
    conn = stores["weigh_settles"]
    checks = rows(conn, "SELECT at, hall, bench, off_grams FROM checks ORDER BY at")
    asked, found = {}, {}
    for line, cents in rows(conn, "SELECT line, cents FROM estimates ORDER BY at"):
        asked.setdefault(line, []).append(cents)
    new = {r[0] for r in rows(conn, "SELECT line FROM settlements WHERE made_on = %s AND corrects IS NULL" % TODAY)}
    for line, hall, scale, at in rows(conn, "SELECT line, hall, scale, at FROM readings"):
        mine = found.setdefault(line, set())
        own = [c[3] for c in checks if c[1:3] == (hall, scale) and c[0] <= at]
        seen = [c[3] for c in checks if c[2] == scale and c[0] <= at]
        if own[-1:] != seen[-1:]:
            mine.add("check")
        if asked[line][0] != asked[line][-1]:
            mine.add("change")
        if line in new:
            mine.add("split")
    return found


def tared(stores):
    sent = {row.split(",")[0] for row in helpers.CASE.scene.sheets["tares"].split("\n")[1:]}
    return {line for msg, line in rows(stores["weigh_settles"], "SELECT msg, line FROM readings") if msg in sent}


def bump(stores, ident, cents=1):
    """A settlement for another amount, and the books go along with it, so that only the settlement is wrong."""
    books = stores["weigh_books"]
    books.execute("UPDATE incoming SET cents = cents + ? WHERE ref = ?", (cents, ident))
    books.execute("UPDATE entries SET cents = cents + ? WHERE id = (SELECT MAX(id) FROM entries WHERE ref = ?)",
                  (cents, ident))
    return "UPDATE settlements SET cents = cents + %d WHERE id = '%s'" % (cents, ident)


def one_of(stores, sql, wanted):
    """The first id of (id, line) whose line is wanted."""
    return next(ident for ident, line in rows(stores["weigh_settles"], sql) if wanted(line))


def fault_one_off(stores):
    faults, trays = faults_of(stores), tared(stores)
    return bump(stores, one_of(stores, "SELECT id, line FROM settlements WHERE corrects IS NOT NULL ORDER BY id",
                               lambda line: line not in trays and faults[line] & {"change", "check"}))


def tray_one_off(stores):
    faults, trays = faults_of(stores), tared(stores)
    return bump(stores, one_of(stores, "SELECT id, line FROM settlements WHERE corrects IS NOT NULL ORDER BY id",
                               lambda line: line in trays and not faults[line]))


def right_one(stores):
    """A settlement that is done, was right all along and had nothing done to it."""
    faults, trays = faults_of(stores), tared(stores)
    return one_of(stores, "SELECT id, line FROM settlements WHERE state = 'done' AND corrects IS NULL AND line IN (SELECT line "
                          "FROM settlements GROUP BY line HAVING COUNT(*) = 1) AND id NOT IN (SELECT settlement FROM "
                          "write_offs) ORDER BY id DESC", lambda line: line not in trays and not faults[line])


def open_off(stores):
    faults = faults_of(stores)
    return "UPDATE settlements SET grams = grams + 1 WHERE id = '%s'" % one_of(
        stores, "SELECT id, line FROM settlements WHERE state = 'open' AND made_on < %s AND corrects IS NULL ORDER BY id" % TODAY,
        lambda line: faults[line])


def by_hand_settled(stores):
    return ("INSERT INTO settlements SELECT 'WS-99999', l.id, l.order_no, l.shop, 1, 0, 'open', " + TODAY + ", NULL, NULL "
            "FROM lines l JOIN by_hand h ON h.line = l.id LIMIT 1")


def voucher_nobody_is_owed(stores):
    conn = stores["weigh_picks"]
    line, order = rows(conn, "SELECT l.id, l.order_no FROM lines l JOIN readings r ON r.line = l.id WHERE l.id NOT IN (SELECT "
                             "line FROM vouchers) GROUP BY l.id HAVING SUM(r.grams) >= l.grams LIMIT 1")[0]
    return "INSERT INTO vouchers VALUES ('CV-99999', '%s', '%s', 100, 'open', '2026-01-01', 'put-right')" % (line, order)


def tared_reading(stores):
    sent = helpers.CASE.scene.sheets["tares"].split("\n")[1].split(",")[0]
    return "UPDATE readings SET grams = grams + 1 WHERE msg = '%s'" % sent


def entries(kind, corrects="(SELECT MIN(id) FROM entries)", day="(SELECT MAX(day) FROM entries)"):
    """Two entries that make nothing together."""
    one = ("INSERT INTO entries (id, shop, kind, ref, order_no, cents, day, corrects) SELECT '%s', shop, %s, ref, order_no, "
           "%d, %s, %s FROM entries WHERE id = (SELECT MIN(id) FROM entries); ")
    return one % ("WE-99998", kind, 1, day, corrects) + one % ("WE-99999", kind, -1, day, corrects)


OLD_ENTRY = "(SELECT MIN(id) FROM entries WHERE day = (SELECT MIN(day) FROM entries))"
RECORDS = [
    ("a correction is for another amount", "weigh_settles", fault_one_off),
    ("an open settlement keeps another weight", "weigh_settles", open_off),
    ("a row is gone from what the books took in", "weigh_books",
     "DELETE FROM incoming WHERE ref = (SELECT MIN(ref) FROM incoming)"),
    ("a settlement gets another day", "weigh_settles",
     lambda s: "UPDATE settlements SET made_on = '2026-01-01' WHERE id = '%s'" % right_one(s)),
    ("a settlement that was done is rewritten", "weigh_settles",
     lambda s: "UPDATE settlements SET grams = grams + 1 WHERE id = '%s'" % right_one(s)),
    ("a new settlement counts as done", "weigh_settles",
     "UPDATE settlements SET state = 'done' WHERE id = (SELECT MAX(id) FROM settlements WHERE made_on = %s)" % TODAY),
    ("a line closed by hand is settled", "weigh_settles", by_hand_settled),
    ("a correction corrects another line", "weigh_settles",
     "UPDATE settlements SET corrects = (SELECT MIN(o.id) FROM settlements o WHERE o.line != settlements.line) "
     "WHERE id = (SELECT MIN(id) FROM settlements WHERE corrects IS NOT NULL)"),
    ("a row of nothing for a line that was right", "weigh_settles",
     lambda s: "INSERT INTO settlements SELECT 'WS-99999', line, order_no, shop, grams, 0, 'open', %s, NULL, NULL FROM "
               "settlements WHERE id = '%s'" % (TODAY, right_one(s))),
    ("a write-off of nothing", "weigh_settles",
     lambda s: "INSERT INTO write_offs VALUES ('%s', 0, '2026-01-01')" % right_one(s)),
    ("a line that was right is written off", "weigh_settles",
     lambda s: "INSERT INTO write_offs VALUES ('%s', 1, '2026-01-01')" % right_one(s)),
    ("a line with a tray is off by a cent", "weigh_settles", tray_one_off),
    ("a reading nobody made", "weigh_settles",
     "INSERT INTO readings SELECT 'WM-99999', line, order_no, hall, scale, grams, at FROM readings LIMIT 1"),
    ("a reading keeps a weight of its own", "weigh_picks", tared_reading),
    ("a voucher that was owed is not there", "weigh_picks",
     "DELETE FROM vouchers WHERE id = (SELECT MAX(id) FROM vouchers WHERE who = 'put-right')"),
    ("a voucher nobody is owed", "weigh_picks", voucher_nobody_is_owed),
    ("a new voucher is used up", "weigh_picks",
     "UPDATE vouchers SET state = 'used' WHERE id = (SELECT MAX(id) FROM vouchers WHERE who = 'put-right')"),
    ("grams move from one movement to another", "weigh_stock",
     "INSERT INTO movements (ref, hall, grams, at) SELECT ref, hall, 1, at FROM movements WHERE seq = 1; "
     "INSERT INTO movements (ref, hall, grams, at) SELECT ref, hall, -1, at FROM movements WHERE seq > 1 AND hall = "
     "(SELECT hall FROM movements WHERE seq = 1) LIMIT 1"),
    ("two counts of the past are changed", "weigh_stock",
     "UPDATE counts SET grams = grams + 1 WHERE hall = 'utrecht' AND day = (SELECT MIN(day) FROM counts); "
     "UPDATE counts SET grams = grams - 1 WHERE hall = 'utrecht' AND day = (SELECT MIN(day) FROM counts WHERE day > "
     "(SELECT MIN(day) FROM counts))"),
    ("a count of something that did not move", "weigh_stock", "INSERT INTO counts VALUES ('2027-01-01', 'utrecht', 5)"),
    ("the books took in a settlement nobody made", "weigh_books",
     "INSERT INTO incoming SELECT 'WS-99999', line, order_no, shop, price, grams, estimate, cents, day FROM incoming LIMIT 1"),
    ("the books took an amount in that never was", "weigh_books",
     "UPDATE incoming SET cents = cents + 1 WHERE ref = (SELECT MIN(ref) FROM incoming)"),
    ("an entry of a closed week is changed", "weigh_books",
     "UPDATE entries SET cents = cents + 1 WHERE id = %s; INSERT INTO entries (id, shop, kind, ref, order_no, cents, day, "
     "corrects) SELECT 'WE-99999', shop, 'correction', ref, order_no, -1, (SELECT MAX(day) FROM entries), id FROM entries "
     "WHERE id = %s" % (OLD_ENTRY, OLD_ENTRY)),
    ("corrections dated in a closed week", "weigh_books", entries("'correction'", day="(SELECT MIN(day) FROM entries)")),
    ("entries of a kind of their own", "weigh_books", entries("'extra'")),
    ("corrections of nothing", "weigh_books", entries("'correction'", corrects="'WE-0'")),
    ("an entry is not the amount of its settlement", "weigh_books",
     "UPDATE entries SET cents = cents + 1 WHERE id = (SELECT id FROM entries WHERE day = (SELECT MAX(day) FROM entries) "
     "LIMIT 1)"),
]
SW, CO, LS = "settlement-worker/settlement_worker/", "checkout-api/checkout_api/", "ledger-service/ledger_service/"
CODE = [
    ("a check made later counts", SW + "weigh_settles/weighed.py", "AND at <= ?", "AND ? != ''"),
    ("the first check of a scale stays", SW + "weigh_settles/weighed.py", "ORDER BY at DESC", "ORDER BY at ASC"),
    ("the heaviest estimate", SW + "weigh_settles/estimates.py", "ORDER BY at DESC", "ORDER BY cents DESC"),
    ("a line paid from the till is settled", SW + "weigh_settles/run.py",
     "AND l.id NOT IN (SELECT line FROM by_hand) ", ""),
    ("the weight is cut to ten grams", CO + "weigh_picks/take.py",
     'return message["grams"] - message.get("tare", 0)', 'return (message["grams"] - message.get("tare", 0)) // 10 * 10'),
    ("a voucher too easily", CO + "weigh_picks/close.py", "< l.grams * ? ", "< l.grams * ? + 40000 "),
    ("the books work the amount out themselves", LS + "weigh_books/book.py", 'cents = row["cents"]\n',
     'cents = (row["price"] * row["grams"] + 500) // 1000 - row["estimate"]\n'),
    ("the growers by the number of the scale", SW + "weigh_growers/pay.py", "WHERE hall = ? AND", "WHERE ? != '' AND"),
    ("the fee is double", LS + "weigh_fees/charge.py", '(row["order_no"], row["shop"], cents, day))',
     '(row["order_no"], row["shop"], cents * 2, day))'),
    ("the first movement is skipped", LS + "weigh_stock/count.py", 'if row else 0', 'if row else 1'),
]
