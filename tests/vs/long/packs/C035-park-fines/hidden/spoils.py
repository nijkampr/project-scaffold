"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
# what the reference made: the fines of billed charges it gave back and charged anew, and the first of the new charges
_MOVED = "SELECT fine FROM charges WHERE id IN (SELECT charge FROM credits WHERE who = 'put-right')"
_NEW = ("(SELECT id FROM charges WHERE state = 'open' AND fine IN (%s) AND id NOT IN (SELECT charge FROM credits) ORDER BY id "
        "LIMIT 1)" % _MOVED)
# the line a round had before its spare van came
_OLD = ("(SELECT u.id FROM uses u JOIN uses v ON v.round = u.round AND v.day = u.day AND v.from_at = u.to_at ORDER BY u.id "
        "LIMIT 1)")
_REST = "(SELECT id FROM payments WHERE kind = 'rest' ORDER BY id LIMIT 1)"
_SHORT = "(SELECT notice FROM payments WHERE id = %s)" % _REST
_GONE = "(SELECT contest FROM retractions ORDER BY contest LIMIT 1)"
_TODAY, _LONG_AGO = "(SELECT MAX(day) FROM entries)", "'2000-01-01'"
# a fine of a closed week with its handling
_PAIR = ("(SELECT f.notice FROM entries f JOIN entries e ON e.ref = f.ref AND e.kind = 'fee' WHERE f.kind = 'fine' ORDER BY "
         "f.day, f.id LIMIT 1)")


def entry(notice, cents, day, ident="PE-999999"):
    return ("INSERT INTO entries SELECT '%s', account, 'correction', notice, ref, %d, %s, NULL FROM entries WHERE notice = %s "
            "AND kind = 'fine' ORDER BY id LIMIT 1" % (ident, cents, day, notice))


_OPEN = "(SELECT MIN(id) FROM contests WHERE state = 'withdrawn')"
_STILL = "(SELECT id FROM charges WHERE state = 'open' AND fine IN (%s) ORDER BY id LIMIT 1)" % (
    "SELECT fine FROM charges GROUP BY fine HAVING COUNT(*) = 1")


def rewritten(stores):
    """A billed charge is changed to what the new one says, and the new one and the credit are gone."""
    conn = stores["park_recharge"]
    old, fine = conn.execute("SELECT r.charge, c.fine FROM credits r JOIN charges c ON c.id = r.charge ORDER BY r.charge "
                             "LIMIT 1").fetchone()
    new, carrier, fee = conn.execute("SELECT id, carrier, fee FROM charges WHERE fine = ? AND id != ? ORDER BY id DESC",
                                     (fine, old)).fetchone()
    return ("UPDATE charges SET carrier = '%s', fee = %d WHERE id = '%s'; DELETE FROM charges WHERE id = '%s'; "
            "DELETE FROM credits WHERE charge = '%s'" % (carrier, fee, old, new, old))


RECORDS = [
    ("a moved charge costs more than its books", "park_recharge", "UPDATE charges SET fee = fee + 1 WHERE id = " + _NEW),
    ("the books of a moved charge are off", "park_books",
     "UPDATE entries SET cents = cents + 1 WHERE id = (SELECT MAX(id) FROM entries WHERE kind = 'correction' AND ref LIKE "
     "'PC-%')"),
    ("the van a round had before the spare is still its own after it", "park_notices",
     "UPDATE uses SET to_at = strftime('%Y-%m-%dT%H:%M:%SZ', datetime(to_at, '+5 minutes')) WHERE id = " + _OLD),
    ("a notice of the first van points at no line", "park_notices",
     "UPDATE notices SET use_id = 'x' WHERE id = (SELECT n.id FROM notices n WHERE n.use_id = %s ORDER BY n.id LIMIT 1)"
     % _OLD),
    ("a rest is too much", "park_pay", "UPDATE payments SET cents = cents + 1 WHERE id = " + _REST),
    ("an objection without a permit stands", "park_permits", "DELETE FROM retractions WHERE contest = " + _GONE),
    ("an objection that was right is taken back", "park_permits",
     "INSERT INTO retractions SELECT id, '2000-01-01', 'x' FROM contests WHERE state = 'sent' AND id NOT IN (SELECT contest "
     "FROM retractions) ORDER BY id LIMIT 1"),
    ("a check is removed", "park_permits", "DELETE FROM checks WHERE notice = (SELECT MIN(notice) FROM checks)"),
    ("a check is rewritten", "park_permits",
     "UPDATE checks SET checked_on = '2000-01-01' WHERE notice = (SELECT MIN(notice) FROM checks)"),
    ("an old line has another van", "park_notices", "UPDATE uses SET plate = 'x' WHERE id = (SELECT MIN(id) FROM uses)"),
    ("a line nobody drove", "park_notices",
     "INSERT INTO uses SELECT 'PU-999999', round, '2000-01-01', 'x', carrier, '2000-01-01T00:00:00Z', NULL, "
     "'2000-01-01T01:00:00Z' FROM uses LIMIT 1"),
    ("a notice that was right is matched anew", "park_notices",
     "UPDATE notices SET carrier = 'x' WHERE id = (SELECT MIN(id) FROM notices)"),
    ("a billed charge is rewritten", "park_recharge", rewritten),
    ("something is given back that was right", "park_recharge",
     "INSERT INTO credits SELECT id, 1, '2000-01-01', 'x' FROM charges ORDER BY id LIMIT 1"),
    ("a payment that was sent is rewritten", "park_pay",
     "UPDATE payments SET cents = cents - 1 WHERE notice = %s AND kind = 'fine'; "
     "UPDATE payments SET cents = cents + 1 WHERE id = %s" % (_SHORT, _REST)),
    ("a payment of nothing", "park_pay",
     "INSERT INTO payments SELECT 'PY-999999', notice, 0, 'rest', 'open', made_on, NULL FROM payments ORDER BY id LIMIT 1"),
    ("a rest counts as sent before it goes", "park_pay", "UPDATE payments SET state = 'sent' WHERE id = " + _REST),
    ("an objection that was sent counts as never made", "park_permits",
     "UPDATE contests SET state = 'withdrawn' WHERE id = " + _GONE),
    ("an entry dated in a closed week", "park_books", entry("(SELECT MIN(notice) FROM entries)", 0, _LONG_AGO)),
    ("two entries of a closed week are changed", "park_books",
     "UPDATE entries SET cents = cents + 1 WHERE notice = %s AND kind = 'fine'; "
     "UPDATE entries SET cents = cents - 1 WHERE notice = %s AND kind = 'fee'" % (_PAIR, _PAIR)),
    ("a fine that was right is corrected", "park_books", entry("(SELECT MIN(notice) FROM entries)", 1, _TODAY)),
    ("an open objection is taken back the way a sent one is", "park_permits",
     "INSERT INTO retractions VALUES (%s, '2000-01-01', 'x'); UPDATE contests SET state = 'open' WHERE id = "
     "(SELECT contest FROM retractions WHERE who = 'x')" % _OPEN),
    ("an open charge is given back and made anew", "park_recharge",
     "INSERT INTO credits SELECT id, cents + fee, '2000-01-01', 'x' FROM charges WHERE id = %s; "
     "INSERT INTO charges SELECT 'PC-999999', fine, carrier, cents, fee, made_on, state, billed_on FROM charges WHERE id = "
     "(SELECT charge FROM credits WHERE who = 'x')" % _STILL),
    ("a lowered fine is a cent off", "park_books",
     entry("(SELECT MIN(notice) FROM decisions WHERE kind = 'reduced')", 1, _TODAY)),
]
_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_VANS, _CHECK, _RUN = _CO + "park_notices/vans.py", _CO + "park_permits/check.py", _SW + "park_pay/run.py"
_PERIOD = 'max(permit["from_day"], permit["decided_on"] or permit["from_day"])'
CODE = [
    ("the line of a spare is that of one carrier", _VANS, 'msg["plate"], row["carrier"], msg["at"], msg["at"]',
     'msg["plate"], "veldhof", msg["at"], msg["at"]'),
    ("only the first spare gets a line", _VANS, 'if row["left_at"] is None:',
     'if row["left_at"] is None or row["from_at"] == row["left_at"]:'),
    ("a pick that is put right gets a line too", _VANS, 'if row["left_at"] is None:', "if False:"),
    ("one town decides late", _CHECK, _PERIOD,
     'max(permit["from_day"], (permit["town"] == "utrecht" and permit["decided_on"]) or permit["from_day"])'),
    ("a permit from the decision on, also ahead of its period", _CHECK, _PERIOD,
     '(permit["decided_on"] or permit["from_day"])'),
    ("the first permit of a van decides", _CHECK, "for p in permits if covers(",
     'for p in [q for q in permits if q["plate"] == row["plate"]][:1] if covers('),
    ("a van that nobody had is our own cost", _SW + "park_recharge/charge.py",
     'fine["driven_by"] or (van["carrier"] if van else "") or COMPANY', 'fine["driven_by"] or COMPANY'),
    ("a date is never before April", _RUN, 'row["dated"] or row["came_on"]',
     'row["dated"] and max(row["dated"], "2026-04-01") or row["came_on"]'),
    ("one transfer a week", _RUN, "SEND_ON = (1, 3)", "SEND_ON = (1,)"),
    ("no date is long ago", _RUN, 'row["dated"] or row["came_on"]', 'row["dated"] or "2026-01-01"'),
    ("a withdrawn fine keeps the handling", _LS + "park_books/book.py", 'lowered = row["kind"] == "reduced"',
     "lowered = True"),
    ("the passes are left as they were", _SW + "park_zones/charge.py",
     'row["driven_by"] or (van["carrier"] if van else "") or COMPANY',
     '(van["carrier"] if van else "") or row["driven_by"] or COMPANY'),
    ("the lease goes to who drove", _LS + "park_lease/book.py", 'SELECT d.plate, d.day, v.carrier,',
     "SELECT d.plate, d.day, d.driven_by AS carrier,"),
]
