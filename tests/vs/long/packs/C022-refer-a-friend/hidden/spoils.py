"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_NEWEST = ("(SELECT g.id FROM grants g JOIN orders o USING (order_no) WHERE g.state = 'active' AND substr(o.delivered_at, 1, "
           "10) < date(g.day, '-3 days') ORDER BY CAST(substr(g.id, 4) AS INTEGER) DESC LIMIT 1)")
_CLOSED = ("(SELECT id FROM entries WHERE kind = 'cost' AND day < (SELECT MAX(sent_on) FROM statements) "
           "ORDER BY day, id LIMIT 1)")
_OPEN_DAY = "(SELECT MAX(day) FROM entries)"
_REFUND = "(SELECT id FROM refunds ORDER BY id LIMIT 1)"

RECORDS = [
    ("a refund is gone", "refer_returns", "DELETE FROM refunds WHERE id = " + _REFUND),
    ("a refund has another reason", "refer_returns", "UPDATE refunds SET reason = 'x' WHERE id = " + _REFUND),
    ("somebody signed up who did not", "refer_invites",
     "INSERT INTO invites VALUES ('IV-99999', 'XX000', 'K-1', 'K-2', '2026-01-01', 'open')"),
    ("an account has moved", "refer_invites",
     "UPDATE accounts SET house = 'x' WHERE id = (SELECT MIN(id) FROM accounts)"),
    ("spent credit can be spent again", "refer_rewards",
     "UPDATE grants SET state = 'active' WHERE id = (SELECT MIN(id) FROM grants WHERE state = 'used')"),
    ("those behind one door stay open", "refer_invites", "UPDATE invites SET state = 'open' WHERE state = 'refused'"),
    ("an invitation that counts is refused", "refer_invites",
     "UPDATE invites SET state = 'refused' WHERE id = (SELECT MAX(id) FROM invites WHERE state = 'open')"),
    ("a new grant does not count", "refer_rewards", "UPDATE grants SET state = 'withdrawn' WHERE id = " + _NEWEST),
    ("a new grant is for another order", "refer_rewards", "UPDATE grants SET order_no = 'x' WHERE id = " + _NEWEST),
    ("a line of a sent week is changed and put level", "refer_costs",
     "CREATE TEMP TABLE one AS SELECT id, invite FROM entries WHERE id = %s; UPDATE entries SET cents = cents + 1 WHERE id = "
     "(SELECT id FROM one); INSERT INTO entries SELECT 'RC-X', invite, NULL, 'correction', -1, %s, id FROM one;"
     % (_CLOSED, _OPEN_DAY)),
    ("a line is added to a sent week", "refer_costs",
     "INSERT INTO entries SELECT 'RC-X', invite, NULL, 'correction', 0, (SELECT MIN(day) FROM entries), id FROM entries "
     "WHERE id = %s" % _CLOSED),
    ("a new line is off", "refer_costs",
     "UPDATE entries SET cents = cents + 1 WHERE id = (SELECT MAX(id) FROM entries WHERE kind = 'correction')"),
]

_CO, _SW = "checkout-api/checkout_api/refer_invites/", "settlement-worker/settlement_worker/"
_RUN, _LS = _SW + "refer_rewards/run.py", "ledger-service/ledger_service/"
CODE = [
    ("a customer counts as new", _CO + "signup.py", 'if home or known and known["since"] < message["day"]', "if home"),
    ("capitals make another door", _CO + "door.py", '"".join(address[part].split()).upper()', '"".join(address[part].split())'),
    ("a postcode is a door", _CO + "door.py", 'for part in ("postcode", "house")', 'for part in ("postcode",)'),
    ("the friend gets it twice", _SW + "refer_rewards/grants.py", 'for side in ("inviter", "friend"):',
     'for side in ("inviter", "friend", "friend"):'),
    ("each side gets the account of the other", _SW + "refer_rewards/grants.py",
     "(ident, invite[\"id\"], invite[side], side,", "(ident, invite[\"id\"], invite[\"friend\"], side,"),
    ("an early delivery hour is not seen", _RUN, "AND seq > ? AND cents >= ? ORDER BY seq",
     "AND seq > ? AND cents >= ? AND substr(delivered_at, 12, 2) > '09' ORDER BY seq"),
    ("a small order is the first", _RUN, "WHERE account = ? AND cents >= ? AND state", "WHERE account = ? AND ? > 0 AND state"),
    ("a refused invitation gives credit", _RUN, "friend = ? AND state = 'open'", "friend = ?"),
    ("the lines have to add up to more than the order", _SW + "refer_returns/whole.py", "cents >= order[0]", "cents > order[0]"),
    ("no line is booked higher than the old amount", _LS + "refer_costs/book.py", '0) + row["cents"]',
     '0) + min(row["cents"], 750)'),
    ("a box for a refused invitation", _SW + "refer_welcome/boxes.py", "friend = ? AND state = 'open'", "friend = ?"),
    ("an early delivery is not counted", _LS + "refer_totals/count.py", "WHERE seq > ? ORDER BY seq",
     "WHERE seq > ? AND substr(delivered_at, 12, 2) != '09' ORDER BY seq"),
]
