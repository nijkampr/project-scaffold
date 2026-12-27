"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def pick(stores, where):
    """The number of one pick as it was handed out, that the repair does not otherwise have to touch."""
    return stores["standin_picks"].execute("SELECT msg FROM picks WHERE " + where + " ORDER BY msg LIMIT 1").fetchone()[0]


_PLAIN = "ok = 1 AND state = 'in' AND off_cents = 0 AND grams = 0"


def on_offer(stores):
    """A debit that is still open, for a line that was on an offer."""
    offers = [r[0] for r in stores["standin_picks"].execute("SELECT msg FROM picks WHERE off_cents > 0 AND ok = 1 AND state = 'in'")]
    for msg in offers:
        if stores["standin_debits"].execute("SELECT 1 FROM debits WHERE pick = ? AND state = 'open'", (msg,)).fetchone():
            return "UPDATE debits SET cents = cents + 1 WHERE pick = '%s'" % msg


def weighed(stores):
    """A share of a weighed stand-in."""
    for row in stores["standin_picks"].execute("SELECT msg FROM picks WHERE grams > 0 AND ok = 1 AND state = 'in'"):
        entry = stores["standin_shares"].execute("SELECT id FROM entries WHERE pick = ? ORDER BY day DESC, id DESC", (row[0],)).fetchone()
        if entry:
            return "UPDATE entries SET cents = cents + 1 WHERE id = '%s'" % entry[0]


def switched_off(stores):
    """A pick that was debited against the switch says again that it was fine."""
    for row in stores["standin_debits"].execute("SELECT pick FROM debits ORDER BY pick"):
        if stores["standin_picks"].execute("SELECT 1 FROM picks WHERE msg = ? AND ok = 0", (row[0],)).fetchone():
            return "UPDATE picks SET ok = 1 WHERE msg = '%s'" % row[0]


def taken_out(stores):
    """A pick another one took the place of is in the tote again."""
    return ("UPDATE picks SET state = 'in' WHERE msg = (SELECT msg FROM picks WHERE state = 'replaced' AND ok = 1 "
            "ORDER BY at DESC LIMIT 1)")


RECORDS = [
    ("a debit after an offer is a cent high", "standin_debits", on_offer),
    ("a share of a weighed one is a cent high", "standin_shares", weighed),
    ("a pick against the switch still counts as allowed", "standin_picks", switched_off),
    ("a pick that was taken out is in the tote", "standin_picks", taken_out),
    ("money back is gone", "standin_credits",
     "DELETE FROM credits WHERE id = (SELECT id FROM credits WHERE state = 'open' ORDER BY day DESC, id DESC LIMIT 1)"),
    ("a debit that was sent gets another day", "standin_debits",
     "UPDATE debits SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM debits WHERE state = 'sent')"),
    ("a plain pick counts as taken out", "standin_picks",
     lambda stores: "UPDATE picks SET state = 'replaced' WHERE msg = '%s'" % pick(stores, _PLAIN)),
]
_CO = "checkout-api/checkout_api/"
_PICKS = _CO + "standin_picks/picks.py"
_SW, _LS = "settlement-worker/settlement_worker/", "ledger-service/ledger_service/standin_shares/"
_SAID = 'if moment(row["at"]) <= moment(at)]'
_LAST = 'return not said or bool(max(said)[2])'
_SWAP = ('conn.execute("UPDATE picks SET state = \'replaced\' WHERE msg = ?", (message["instead_of"],))')
_LINE = ('conn.execute("UPDATE picks SET state = \'replaced\' WHERE order_no = ? AND line = ?", '
         '(message["order_no"], message["line"]))')
_GUARD = 'if message.get("instead_of"):\n            ' + _SWAP
CODE = [
    ("a turn off is read without its zone", _PICKS, _SAID,
     'if (moment(row["at"]) if row["allowed"] else moment(row["at"]).replace(tzinfo=dt.timezone.utc)) <= moment(at)]'),
    ("a turn after the line counts", _PICKS, _SAID, "]"),
    ("off once is off for good", _PICKS, _LAST, "return all(one[2] for one in said)"),
    ("the turn that came in last counts", _PICKS, _LAST, "return not said or bool(said[-1][2])"),
    ("another one instead takes out other orders too", _PICKS, _SWAP,
     'conn.execute("UPDATE picks SET state = \'replaced\' WHERE msg = ? OR order_no != ?", '
     '(message["instead_of"], message["order_no"]))'),
    ("only the first swap of a line counts", _PICKS, _SWAP,
     'conn.execute("UPDATE picks SET state = \'replaced\' WHERE msg = ? AND msg < \'SP-5\'", (message["instead_of"],))'),
    ("any later article takes the place of the earlier one", _PICKS, _GUARD, "if True:\n            " + _LINE),
    ("another one instead empties the line", _PICKS, _SWAP, _LINE),
    ("the offer is not taken off", _SW + "standin_debits/run.py", 'return min(value(row), paid)',
     'return min(value(row), row["cents_each"] * row["short"])'),
    ("one reason is left out", _SW + "standin_credits/run.py", "('refused', 'not_wanted', 'allergy')", "('refused', 'not_wanted')"),
    ("a cancelled share comes off another line", _LS + "book.py",
     '"UPDATE entries SET cents = cents + ? WHERE id = ?", (gap, now[-1]["id"])',
     '"UPDATE entries SET cents = 0 WHERE ? < 0 AND pick != (SELECT pick FROM entries WHERE id = ?)", (gap, now[-1]["id"])'),
    ("the statement does not add up", _LS + "statement.py", "SUM(cents) AS cents", "SUM(cents) + COUNT(*) - 1 AS cents"),
    ("a closed week is not put right", _LS + "book.py",
     '        conn.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?)",\n                     (store.next_id(conn), row["shop"], '
     'row["pick"], gap, day, entries[0]["id"]))', "        pass"),
    ("a closed week is rewritten", _LS + "book.py", 'now = [entry for entry in entries if entry["day"] >= opened]',
     "now = entries"),
    ("a weighed one as a piece", _LS + "book.py", 'if row["grams"]:', "if False:"),
    ("the till charges the price before the offer", _CO + "standin_counter/counter.py", 'return min(row["sub_qty"] * row["sub_cents"], paid)',
     'return min(row["sub_qty"] * row["sub_cents"], row["cents_each"] * row["short"])'),
]
