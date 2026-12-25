"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_TAKE = "checkout-api/checkout_api/plan_uses/take.py"
_DESK = "checkout-api/checkout_api/plan_desk/changes.py"
_EFFECTIVE = '"MIN(COALESCE(tapped_at, received_at), received_at) DESC, received_at DESC LIMIT 1"'
_RUN = "settlement-worker/settlement_worker/plan_renewals/run.py"
_BOOK = "ledger-service/ledger_service/plan_books/book.py"
_EARNED = 'return row["cents"] * served(row, stopped) // row["days"]'


def _order(moment):
    return '"%s DESC, received_at DESC LIMIT 1"' % moment


def _charges(state, count):
    """New charges that wait, for a member of the desk in that state."""
    def fill(stores):
        member = stores["plan_desk"].execute("SELECT member FROM members WHERE state = '%s' ORDER BY member" % state
                                             ).fetchone()[0]
        return "".join("INSERT INTO charges VALUES ('PG-99990%d', '%s', 799, '2029-01-01', 30, 'pending', '2029-01-01', "
                       "NULL);" % (n, member) for n in range(count))
    return fill


_FIRST_CHANGE = "(SELECT MIN(msg) FROM changes)"
_FREE_DROP = "(SELECT MIN(drop_id) FROM uses WHERE state = 'none')"
_FAILED = "(SELECT MIN(id) FROM charges WHERE state = 'failed')"
RECORDS = [
    ("a message is gone", "plan_desk", "DELETE FROM changes WHERE msg = " + _FIRST_CHANGE),
    ("a message says something else", "plan_desk", "UPDATE changes SET kind = 'x' WHERE msg = " + _FIRST_CHANGE),
    ("a member is made up", "plan_desk", "INSERT INTO members VALUES ('MB-0', 'month', '2026-01-01', 'active')"),
    ("a member who was fine is paused", "plan_desk", "UPDATE members SET state = 'paused' WHERE member = (SELECT "
     "MIN(member) FROM members WHERE state = 'active' AND member NOT IN (SELECT member FROM changes))"),
    ("a free drop counts as given up", "plan_uses", "UPDATE uses SET state = 'dropped' WHERE drop_id = " + _FREE_DROP),
    ("a free drop gets an amount", "plan_uses", "UPDATE uses SET cents = 5 WHERE drop_id = " + _FREE_DROP),
    ("a drop is made up", "plan_uses", "INSERT INTO uses SELECT 'DL-0', order_no, member, day, 'same', 0, 'none', at FROM "
     "uses WHERE drop_id = " + _FREE_DROP),
    ("a fee that is owed is given back", "plan_uses", "INSERT INTO credits SELECT drop_id, cents, day, 'x' FROM uses WHERE "
     "state = 'collected' AND drop_id NOT IN (SELECT drop_id FROM credits) ORDER BY drop_id LIMIT 1"),
    ("a failed charge is called back", "plan_renewals", "UPDATE charges SET state = 'cancelled' WHERE id = " + _FAILED),
    ("a failed charge is paid back", "plan_renewals",
     "INSERT INTO repayments SELECT id, cents, made_on, 'x' FROM charges WHERE id = " + _FAILED),
    ("a charge that is owed is called back", "plan_renewals", "UPDATE charges SET state = 'cancelled' WHERE id = (SELECT "
     "MIN(id) FROM charges WHERE state = 'pending')"),
    ("a plan is paid up to another day", "plan_renewals",
     "UPDATE plans SET paid_until = '2020-01-01' WHERE member = (SELECT MIN(member) FROM plans)"),
    ("somebody who paused gets a new charge", "plan_renewals", _charges("paused", 1)),
    ("a member gets two new charges", "plan_renewals", _charges("active", 2)),
    ("a refund that was sent is rewritten", "plan_refunds",
     "UPDATE refunds SET cents = cents + 1 WHERE id = (SELECT MIN(refund) FROM takebacks);"
     "UPDATE takebacks SET cents = cents + 1 WHERE refund = (SELECT MIN(refund) FROM takebacks)"),
    ("an open refund is taken back", "plan_refunds",
     "INSERT INTO refunds VALUES ('PF-0', 'MB-0', 'PG-0', 0, 'open', '2026-01-01', NULL);"
     "INSERT INTO takebacks VALUES ('PF-0', 0, '2026-01-01', 'x')"),
    ("a cent of a refund is taken back that was owed", "plan_refunds", "INSERT INTO takebacks SELECT id, 1, made_on, 'x' "
     "FROM refunds WHERE state = 'sent' AND id NOT IN (SELECT refund FROM takebacks) ORDER BY id LIMIT 1"),
    ("a period that still runs has a cent in the books", "plan_books",
     "INSERT INTO entries SELECT 'PE-999999', charge, 'income', 1, day FROM incoming WHERE charge NOT IN "
     "(SELECT charge FROM entries) AND date(from_day, '+' || days || ' days') > day ORDER BY from_day DESC LIMIT 1"),
    ("a period that is over is left for the night", "plan_books",
     "INSERT INTO incoming VALUES ('PG-999999', 'MB-0', 799, '2025-01-01', 30, '2025-01-01')"),
]
CODE = [
    ("a free order is free for one day", _TAKE, '"SELECT 1 FROM uses WHERE member = ? AND order_no = ?",\n'
     '                        (drop["member"], drop["order"])',
     '"SELECT 1 FROM uses WHERE member = ? AND order_no = ? AND (day = ? OR kind != \'free\')",\n'
     '                        (drop["member"], drop["order"], drop["day"])'),
    ("an order on a day with a free one is free too", _TAKE, '"SELECT 1 FROM uses WHERE member = ? AND order_no = ?",\n'
     '                        (drop["member"], drop["order"])',
     '"SELECT 1 FROM uses WHERE member = ? AND (order_no = ? OR (day = ? AND kind = \'free\'))",\n'
     '                        (drop["member"], drop["order"], drop["day"])'),
    ("a second van costs a paused member again", _TAKE, '(drop["member"], drop["order"])).fetchone():',
     '(drop["member"], drop["order"])).fetchone() and member["state"] == "active":'),
    ("a resume just before an end undoes it", _DESK, _EFFECTIVE, _order(
        "CASE WHEN kind = 'end' THEN strftime('%Y-%m-%dT%H:%M:%SZ', tapped_at, '-3 hours') ELSE "
        "MIN(COALESCE(tapped_at, received_at), received_at) END")),
    ("what is older than somebody else's tap changes nothing", _DESK,
     '        state = state_at(conn, message["member"], "9999") if row else None\n',
     '        state = state_at(conn, message["member"], "9999") if row else None\n'
     '        if row and conn.execute("SELECT 1 FROM changes WHERE MIN(tapped_at, received_at) > ?", (message["tapped"],)'
     ').fetchone():\n            state = row["state"]\n'),
    ("an end stands against a phone that is ahead", _DESK, _EFFECTIVE, _order(
        "CASE WHEN kind = 'end' THEN strftime('%Y-%m-%dT%H:%M:%SZ', received_at, '+2 days') ELSE "
        "MIN(COALESCE(tapped_at, received_at), received_at) END")),
    ("a phone that is ahead is believed", _DESK, _EFFECTIVE, _order("COALESCE(tapped_at, received_at)")),
    ("a phone that is ahead counts from a while before it arrived", _DESK, _EFFECTIVE, _order(
        "CASE WHEN tapped_at > received_at THEN strftime('%Y-%m-%dT%H:%M:%SZ', received_at, '-2 hours') ELSE "
        "MIN(COALESCE(tapped_at, received_at), received_at) END")),
    ("the new column sets everybody to active", "checkout-api/checkout_api/plan_desk/store.py",
     'conn.execute("ALTER TABLE changes ADD COLUMN tapped_at TEXT")',
     'conn.execute("ALTER TABLE changes ADD COLUMN tapped_at TEXT")\n        conn.execute("UPDATE members SET state = '
     '\'active\'")\n        conn.commit()'),
    ("a paid charge does not move the date", "settlement-worker/settlement_worker/plan_renewals/bank.py",
     'conn.execute("UPDATE plans SET paid_until = ? WHERE member = ?", (until.isoformat(), row["member"]))', 'pass'),
    ("a failed charge holds the next", _RUN, "AND state = 'pending'", "AND state IN ('pending', 'failed')"),
    ("a charge that was called back holds the next", _RUN, "AND state = 'pending'", "AND state IN ('pending', 'cancelled')"),
    ("a share is rounded to the nearest cent", "settlement-worker/settlement_worker/plan_refunds/run.py",
     'return row["cents"] * unused_days(row["from_day"], days, row["ended_on"]) // days',
     'return (row["cents"] * unused_days(row["from_day"], days, row["ended_on"]) + days // 2) // days'),
    ("a year is booked in whole cents a day", _BOOK, _EARNED,
     'if row["days"] > 30:\n        return served(row, stopped) * (row["cents"] // row["days"])\n    ' + _EARNED),
    ("a plan stopped at once keeps a cent", _BOOK, _EARNED,
     'return row["cents"] * served(row, stopped) // row["days"] or 1'),
    ("a plan stopped halfway keeps all", _BOOK, _EARNED,
     'ran = served(row, stopped)\n    return row["cents"] if ran else 0'),
    ("a gift for a year is shared over thirty days", "settlement-worker/settlement_worker/plan_gifts/run.py",
     'cents = row["cents"] * left // row["days"]', 'cents = row["cents"] * left // period_days'),
    ("the carriers are paid by the order", "ledger-service/ledger_service/plan_tallies/tally.py", "COUNT(drop_id)",
     "COUNT(DISTINCT order_no)"),
]
