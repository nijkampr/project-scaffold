"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def where(stores, sql):
    return [tuple(row) for row in stores.execute(sql)]


def named(stores):
    """The reports the put-right gave a second refund: the article of the same name."""
    return [row[0] for row in where(stores["damage_refunds"], "SELECT report FROM refunds WHERE who = 'put-right'")]


def one_of_the_named(stores):
    mine = set(named(stores))
    ident = next(row[0] for row in where(stores["damage_claims"], "SELECT id, report FROM claims WHERE who = 'put-right' AND "
                                         "corrects IS NOT NULL ORDER BY id") if row[1] in mine)
    return "UPDATE claims SET cents = cents + 1 WHERE id = '%s'" % ident


def one_of_the_capped(stores):
    mine = set(named(stores))
    ident = next(row[0] for row in where(stores["damage_claims"], "SELECT id, report FROM claims WHERE who = 'put-right' AND "
                                         "corrects IS NOT NULL AND carrier != 'veldhof' ORDER BY id") if row[1] not in mine)
    return "UPDATE claims SET cents = cents + 1 WHERE id = '%s'" % ident


def value_of_the_named(stores):
    return "UPDATE damages SET value_cents = value_cents + 1 WHERE report = '%s'" % named(stores)[0]


LATE = "(SELECT report FROM claims WHERE who = 'put-right' AND corrects IS NULL ORDER BY id LIMIT 1)"
# an open claim of Veldhof for something: its week is one that was cut
CUT = "SELECT id FROM claims WHERE carrier = 'veldhof' AND state = 'open' AND who = 'run' AND cents > 0 ORDER BY id"


def less_of_a_week(stores):
    return "UPDATE claims SET cents = cents - 1 WHERE id = (%s LIMIT 1)" % CUT


def money_moved(stores):
    """Within one week: what one report had goes to another, so the week comes to the same and a claim to more than its goods."""
    rows = where(stores["damage_claims"], "SELECT c.id, c.cents, d.delivered_day, d.value_cents FROM claims c JOIN damages d "
                 "USING (report) WHERE c.carrier = 'veldhof' AND c.state = 'open' AND c.who = 'run' ORDER BY c.id")
    import datetime as dt
    week = lambda day: dt.date.fromisoformat(day).isocalendar()[:2]
    for ident, cents, day, value in rows:
        for other, more, then, _ in rows:
            if ident != other and week(day) == week(then) and cents + more > value:
                return ("UPDATE claims SET cents = %d WHERE id = '%s'; UPDATE claims SET cents = 0 WHERE id = '%s';"
                        % (cents + more, ident, other))
    raise SystemExit("no two claims of a week to move money between")


RECORDS = [
    ("a claim of nothing is gone", "damage_claims",
     "DELETE FROM claims WHERE id = (SELECT MIN(id) FROM claims WHERE cents = 0 AND state = 'sent')"),
    ("a paid refund gets another day", "damage_refunds",
     "UPDATE refunds SET paid_on = '2000-01-01' WHERE id = (SELECT MIN(id) FROM refunds WHERE state = 'paid')"),
    ("a damage that nobody reported", "damage_claims",
     "INSERT INTO damages SELECT 'DR-1', order_no, carrier, delivered_day, value_cents, in_time, day FROM damages LIMIT 1"),
    ("a new refund counts as paid", "damage_refunds", "UPDATE refunds SET state = 'paid' WHERE who = 'put-right'"),
    ("a difference is not on the account", "damage_books",
     "DELETE FROM entries WHERE kind = 'correction' AND ref LIKE 'DC-%'"),
    ("a refund of nothing", "damage_refunds",
     "INSERT INTO refunds SELECT 'DF-1', report, 0, 'open', day, NULL, 'x' FROM refunds LIMIT 1"),
    ("the rest is not paid", "damage_refunds", "DELETE FROM refunds WHERE who = 'put-right'"),
    ("the claims keep the old price", "damage_claims", value_of_the_named),
    ("a claim by the old price", "damage_claims", one_of_the_named),
    ("a report from the door counts as late", "damage_reports",
     "UPDATE reports SET in_time = 0 WHERE id = (SELECT MIN(id) FROM reports WHERE source = 'door')"),
    ("the copy of the claims still says late", "damage_claims", "UPDATE damages SET in_time = 0 WHERE report = " + LATE),
    ("a late report is claimed for another amount", "damage_claims",
     "UPDATE claims SET cents = cents + 1 WHERE report = " + LATE),
    ("money goes from one report of a week to another", "damage_claims", money_moved),
    ("a week comes to less than its limit", "damage_claims", less_of_a_week),
    ("the cap before the share", "damage_claims", one_of_the_capped),
    ("a cage is charged at another amount", "damage_cages",
     "UPDATE charges SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM charges WHERE corrects IS NOT NULL)"),
    ("a credit note stays on the account as a charge", "damage_books",
     "DELETE FROM entries WHERE kind = 'correction' AND ref LIKE 'CN-%'"),
]

_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_WITHIN = 'return max(0, min(cents, terms["week_cents"] - used))'
_AMOUNT = 'return min(value_cents * terms["share_pct"] // 100, terms["cap_cents"])'
_OLD = 'return min(value_cents, terms["cap_cents"]) * terms["share_pct"] // 100'
CODE = [
    ("the article is not looked at", _CO + "damage_refunds/run.py", 'if report["article"]:', "if False:"),
    ("claims: the cap before the share", _SW + "damage_claims/run.py", _AMOUNT, _OLD),
    ("the rest of a week goes to one report", _SW + "damage_claims/run.py", _WITHIN,
     'if used and delivered_day < "2026-04-13":\n        return max(0, terms["week_cents"] - used)\n    ' + _WITHIN),
    ("the limit is counted from week to week", _SW + "damage_claims/run.py",
     "return first.isoformat(), (first + dt.timedelta(days=6)).isoformat()", 'return "2000-01-01", "2100-01-01"'),
    ("the second day is too late", _CO + "damage_reports/intake.py", "took.days <= 2", "took.days < 2"),
    ("a credit note below nothing is turned round", _LS + "damage_books/book.py",
     '-abs(row["cents"]), day))', '-row["cents"], day))'),
    ("cages: the cap before the share", _SW + "damage_cages/run.py", _AMOUNT, _OLD),
    ("the tally starts again with each night", _LS + "damage_tally/count.py", "SET pieces = pieces + ?", "SET pieces = ?"),
]
