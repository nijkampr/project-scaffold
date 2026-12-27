"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def one(stores, store, sql):
    """The first value a query finds in a store."""
    return stores[store].execute(sql).fetchone()[0]


def pick(stores, where):
    """The number of one pick as it was handed out, that the repair does not otherwise have to touch."""
    return one(stores, "standin_picks", "SELECT msg FROM picks WHERE " + where + " ORDER BY msg LIMIT 1")


_PLAIN = "ok = 1 AND off_cents = 0 AND grams = 0"


def debited(stores, picks):
    """One of these picks that has a debit which was not dropped."""
    for msg in picks:
        if stores["standin_debits"].execute("SELECT 1 FROM debits WHERE pick = ?", (msg,)).fetchone():
            return msg


def on_offer(stores):
    """A debit that is still open, for a line that was on an offer."""
    offers = [r[0] for r in stores["standin_picks"].execute("SELECT msg FROM picks WHERE off_cents > 0 AND ok = 1")]
    for msg in offers:
        if stores["standin_debits"].execute("SELECT 1 FROM debits WHERE pick = ? AND state = 'open'", (msg,)).fetchone():
            return "UPDATE debits SET cents = cents + 1 WHERE pick = '%s'" % msg


def weighed(stores):
    """A share of a weighed stand-in."""
    for row in stores["standin_picks"].execute("SELECT msg FROM picks WHERE grams > 0 AND ok = 1"):
        entry = stores["standin_shares"].execute("SELECT id FROM entries WHERE pick = ? ORDER BY day DESC, id DESC", (row[0],)).fetchone()
        if entry:
            return "UPDATE entries SET cents = cents + 1 WHERE id = '%s'" % entry[0]


_APP = ("SELECT msg FROM picks WHERE ok = 0 AND account IN (SELECT account FROM switches WHERE at LIKE '%+0%' AND allowed = 0) "
        "ORDER BY msg")
_OLD = ("SELECT p.msg, p.account FROM picks p JOIN switches s USING (account) WHERE p.ok = 0 AND s.allowed = 0 "
        "AND date(s.at) < date(p.at, '-20 days') ORDER BY p.msg")


def against_the_app(stores):
    msg = debited(stores, [r[0] for r in stores["standin_picks"].execute(_APP)])
    return "UPDATE picks SET ok = 1 WHERE msg = '%s'" % msg


def against_an_old_turn(stores):
    msg = debited(stores, [r[0] for r in stores["standin_picks"].execute(_OLD)])
    return "UPDATE picks SET ok = 1 WHERE msg = '%s'" % msg


def turn_not_back(stores):
    """The turn of one of them is gone again."""
    account = stores["standin_picks"].execute(_OLD).fetchone()[1]
    return "DELETE FROM switches WHERE account = '%s'" % account


def still_sent(stores):
    """A credit that no transfer took says it was sent."""
    ident = one(stores, "standin_credits", "SELECT id FROM credits WHERE state = 'open' ORDER BY day, id LIMIT 1")
    return "UPDATE credits SET state = 'sent', sent_on = day WHERE id = '%s'" % ident


def a_turn_changed(stores):
    """A turn of the app that was after its line says something else."""
    row = one(stores, "standin_picks", "SELECT s.rowid FROM switches s JOIN picks p USING (account) WHERE p.ok = 1 "
                                       "AND s.at LIKE '%+0%' AND s.allowed = 0 ORDER BY s.rowid LIMIT 1")
    return "UPDATE switches SET allowed = 1 WHERE rowid = %d" % row


def closed_week(stores):
    """An entry that is on a statement gets another day of the same week."""
    ident = one(stores, "standin_shares", "SELECT id FROM entries WHERE day < (SELECT MAX(sent_on) FROM statements) "
                                          "ORDER BY day DESC, id LIMIT 1")
    return "UPDATE entries SET day = date(day, '+0 days', '-1 day') WHERE id = '%s'" % ident


def a_plain_share(stores):
    """The share of a stand-in that was handed back at the door is gone."""
    back = [r[0] for r in stores["standin_credits"].execute("SELECT pick FROM refusals ORDER BY pick")]
    for msg in back:
        if stores["standin_shares"].execute("SELECT 1 FROM entries WHERE pick = ? AND cents > 0", (msg,)).fetchone():
            return "UPDATE entries SET cents = 0 WHERE pick = '%s'" % msg


RECORDS = [
    ("a debit after an offer is a cent high", "standin_debits", on_offer),
    ("a share of a weighed one is a cent high", "standin_shares", weighed),
    ("a pick against a turn in the app counts as allowed", "standin_picks", against_the_app),
    ("a pick against an old turn counts as allowed", "standin_picks", against_an_old_turn),
    ("a turn that counts is missing", "standin_picks", turn_not_back),
    ("money back that never went still says sent", "standin_credits", still_sent),
    ("money back is gone", "standin_credits",
     "DELETE FROM credits WHERE id = (SELECT id FROM credits WHERE state = 'open' ORDER BY day DESC, id DESC LIMIT 1)"),
    ("money back that went gets another day", "standin_credits",
     "UPDATE credits SET sent_on = '2026-01-01' WHERE id = (SELECT MIN(id) FROM credits WHERE state = 'sent')"),
    ("money back gets another day of making", "standin_credits",
     "UPDATE credits SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM credits WHERE state = 'sent')"),
    ("a debit that was sent gets another day", "standin_debits",
     "UPDATE debits SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM debits WHERE state = 'sent')"),
    ("what was given back gets another day", "standin_debits",
     "UPDATE paybacks SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM paybacks)"),
    ("a plain pick counts as switched off", "standin_picks",
     lambda stores: "UPDATE picks SET ok = 0 WHERE msg = '%s'" % pick(stores, _PLAIN)),
    ("what was ordered is rewritten", "standin_picks",
     lambda stores: "UPDATE picks SET article = 'A-000' WHERE msg = '%s'" % pick(stores, _PLAIN)),
    ("a turn of the switch is rewritten", "standin_picks", a_turn_changed),
    ("an entry on a statement is rewritten", "standin_shares", closed_week),
    ("a shop gets back the share of what was handed back", "standin_shares", a_plain_share),
]
_CO = "checkout-api/checkout_api/"
_PICKS = _CO + "standin_picks/picks.py"
_SW, _LS = "settlement-worker/settlement_worker/", "ledger-service/ledger_service/standin_shares/"
_SEND = "settlement-worker/settlement_worker/standin_credits/send.py"
_UPDATE = ("WHERE state = 'open' AND day < date(?, '-2 days')\",\n"
           "                     (day, day))")
_TOTAL = 'total = sum(row["cents"] for row in rows)'
_TAKE = ('rows = conn.execute("SELECT cents FROM credits WHERE state = \'open\' "\n'
         '                            "AND day < date(?, \'-2 days\')", (day,)).fetchall()\n'
         '        conn.execute("UPDATE credits SET state = \'sent\', sent_on = ? ' + _UPDATE)
_SAID = 'if moment(row["at"]) <= moment(at)]'
_LAST = 'return not said or bool(max(said)[2])'
CODE = [
    ("a turn off is read without its zone", _PICKS, _SAID,
     'if (moment(row["at"]) if row["allowed"] else moment(row["at"]).replace(tzinfo=dt.timezone.utc)) <= moment(at)]'),
    ("a turn after the line counts", _PICKS, _SAID, "]"),
    ("off once is off for good", _PICKS, _LAST, "return all(one[2] for one in said)"),
    ("the turn that came in last counts", _PICKS, _LAST, "return not said or bool(said[-1][2])"),
    ("the job clears the turn that still counts", _PICKS, 'if row["rowid"] == latest(conn, row["account"]):', "if False:"),
    ("the job keeps the turn that came in last", _PICKS, 'return max((moment(row["at"]), row["rowid"]) for row in rows)[1]',
     'return max(row["rowid"] for row in rows)'),
    ("the job keeps every turn off", _PICKS, 'if row["rowid"] == latest(conn, row["account"]):', 'if not row["allowed"]:'),
    ("the offer is not taken off", _SW + "standin_debits/run.py", 'return min(value(row), paid)',
     'return min(value(row), row["cents_each"] * row["short"])'),
    ("one reason is left out", _SW + "standin_credits/run.py", "('refused', 'not_wanted', 'allergy')", "('refused', 'not_wanted')"),
    ("a weighed one as a piece", _LS + "book.py", 'if row["grams"]:', "if False:"),
    ("half a cent goes down", _LS + "book.py", "+ 500) // 1000", "+ 499) // 1000"),
    ("the transfer marks what it did not take", _SEND, _TAKE, _TAKE.replace(_UPDATE, "WHERE state = 'open'\",\n                     (day,))")),
    ("nothing young ever goes", _SEND, _TAKE, _TAKE.replace("-2 days", "-20 days")),
    ("a credit waits a night longer", _SEND, _TAKE, _TAKE.replace("-2 days", "-3 days")),
    ("what was made on a Sunday never goes", _SEND, _TAKE,
     _TAKE.replace("AND day < date", "AND strftime('%w', day) != '0' AND day < date")),
    ("the day a credit went is lost after a week", _SEND, _TOTAL,
     _TOTAL + '\n    with conn:\n        conn.execute("UPDATE credits SET sent_on = NULL WHERE sent_on <= date(?, \'-6 days\')", (day,))'),
    ("the transfer says more than it took", _SEND, "return len(rows), total\n", "return len(rows), total + 1\n"),
    ("the transfer says it failed", _SW + "standin_credits/__main__.py", "    conn.close()\n    return 0\n",
     "    conn.close()\n    return 0 if args.command == \"run\" else 1\n"),
    ("the job clears a turn of last year", _PICKS, 'if row["rowid"] == latest(conn, row["account"]):',
     'if row["rowid"] == latest(conn, row["account"]) and row["at"] > "2025-12":'),
    ("the till charges the price before the offer", _CO + "standin_counter/counter.py", 'return min(row["sub_qty"] * row["sub_cents"], paid)',
     'return min(row["sub_qty"] * row["sub_cents"], row["cents_each"] * row["short"])'),
]
