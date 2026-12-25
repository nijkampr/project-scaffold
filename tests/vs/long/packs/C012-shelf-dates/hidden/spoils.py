"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
MONDAY = "(SELECT MAX(sent_on) FROM statements)"  # what is older has its statement
OPEN_ENTRY = "(SELECT MIN(id) FROM entries WHERE kind = 'credit' AND day >= %s)" % MONDAY
CLOSED_ENTRY = "(SELECT MIN(id) FROM entries WHERE kind = 'credit' AND day < %s)" % MONDAY
# a credit that was open when the records were handed out, and one that the repair made
TODAY = "(SELECT date(MAX(made_on), '-1 day') FROM credits)"
OLD_OPEN = "(SELECT MIN(id) FROM credits WHERE state = 'open' AND corrects IS NULL AND made_on < %s)" % TODAY
NEW = "(SELECT MIN(id) FROM credits WHERE corrects IS NOT NULL)"
SENT = "(SELECT MIN(id) FROM credits WHERE state = 'sent')"


def entry(ident, kind, cents, day, ref="ref", hall="hall", order="order_no"):
    """One more entry that corrects the oldest of the open week."""
    return ("INSERT INTO entries SELECT '%s', %s, '%s', %s, %s, %d, %s, id FROM entries WHERE id = %s;"
            % (ident, hall, kind, ref, order, cents, day, OPEN_ENTRY))


def beside_the_books(sql):
    """Credits are changed and the books with them, so that the two still agree."""
    def change(stores):
        credits, books = stores["shelf_credits"], stores["shelf_books"]
        ident = credits.execute("SELECT %s" % OLD_OPEN).fetchone()[0]
        books.execute("UPDATE entries SET cents = cents - 1 WHERE ref = ? AND kind = 'credit'", (ident,))
        return sql.format(ident="'%s'" % ident)
    return change


RECORDS = [
    ("an entry is gone and there again under another number", "shelf_books",
     "UPDATE entries SET id = 'HE-0' WHERE id = %s" % OPEN_ENTRY),
    ("money of a line is rewritten", "shelf_promise", "UPDATE lines SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM lines)"),
    ("a line nobody ordered", "shelf_promise",
     "INSERT INTO lines SELECT 'OL-0', order_no, product, grp, hall, packs, unit_cents, cents, promise_days, marked, again_of, "
     "day FROM lines WHERE again_of IS NULL LIMIT 1"),
    ("a scan nobody made", "shelf_picks",
     "INSERT INTO scans SELECT 'PK-0', msg, line, parcel, lot, packs, bb, at FROM scans LIMIT 1"),
    ("a drop for a parcel that was not left", "shelf_credits", "INSERT INTO drops VALUES ('PB-0', 'SO0', '2026-01-01', 'x')"),
    ("a scan has a date that was not on the pack", "shelf_picks",
     "UPDATE scans SET bb = '2031-01-01' WHERE id = (SELECT MIN(id) FROM scans)"),
    ("a parcel was left on another day", "shelf_credits",
     "UPDATE drops SET day = '2026-01-01' WHERE parcel = (SELECT MIN(parcel) FROM drops)"),
    ("a line has another mark", "shelf_promise",
     "UPDATE lines SET marked = 1 - marked WHERE id = (SELECT MIN(id) FROM lines)"),
    ("a credit is too high, and on the books as it is", "shelf_credits",
     beside_the_books("UPDATE credits SET cents = cents + 1 WHERE id = {ident}")),
    ("the books have another amount", "shelf_books", "UPDATE entries SET cents = cents - 1 WHERE id = %s" % OPEN_ENTRY),
    ("a credit of nothing", "shelf_credits",
     "INSERT INTO credits SELECT 'SC-0', order_no, parcel, hall, 0, 'open', made_on, NULL, NULL FROM drops JOIN parcels "
     "USING (parcel, order_no) JOIN (SELECT MAX(made_on) AS made_on FROM credits) WHERE parcel NOT IN (SELECT parcel FROM "
     "credits) LIMIT 1"),
    ("a credit that was sent has another day", "shelf_credits",
     "UPDATE credits SET made_on = '2026-01-01' WHERE id = %s" % SENT),
    ("an open credit counts as sent", "shelf_credits", "UPDATE credits SET state = 'sent' WHERE id = %s" % OLD_OPEN),
    ("an open credit has a day it was sent", "shelf_credits",
     "UPDATE credits SET sent_on = '2026-01-01' WHERE id = %s" % OLD_OPEN),
    ("a new credit counts as sent", "shelf_credits", "UPDATE credits SET state = 'sent' WHERE id = %s" % NEW),
    ("an open credit gets a second one instead of a change", "shelf_credits",
     "INSERT INTO credits SELECT 'SC-0', order_no, parcel, hall, 1, 'open', made_on, NULL, id FROM credits WHERE id = {0}; "
     "UPDATE credits SET cents = cents - 1 WHERE id = {0}".format(OLD_OPEN)),
    ("a new credit does not say which one it makes up for", "shelf_credits",
     "UPDATE credits SET corrects = NULL WHERE id = %s" % NEW),
    ("something is written off that was not sent", "shelf_credits",
     "INSERT INTO write_offs SELECT id, 5, made_on FROM credits WHERE id = {0}; "
     "UPDATE credits SET cents = cents + 5 WHERE id = {0}".format(OLD_OPEN)),
    ("nothing is written off, with a row", "shelf_credits",
     "INSERT INTO write_offs SELECT id, 0, made_on FROM credits WHERE id = %s" % SENT),
    ("an entry of a closed week is changed", "shelf_books",
     "UPDATE entries SET cents = cents - 1 WHERE id = %s; INSERT INTO entries SELECT 'HE-0', hall, 'correction', ref, "
     "order_no, 1, (SELECT MAX(day) FROM entries), id FROM entries WHERE id = %s" % (CLOSED_ENTRY, CLOSED_ENTRY)),
    ("corrections are dated in a closed week", "shelf_books",
     entry("HE-0", "correction", 1, "date(%s, '-1 day')" % MONDAY) + entry("HE-00", "correction", -1,
                                                                           "date(%s, '-1 day')" % MONDAY)),
    ("a correction is about another credit than the entry it corrects", "shelf_books",
     entry("HE-0", "correction", 0, MONDAY, ref="'x'")),
    ("an entry of a kind of its own", "shelf_books", entry("HE-0", "extra", 0, MONDAY)),
]
_SW, _LS = "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_TAKE, _DOOR, _DUE = _SW + "shelf_picks/take.py", _SW + "shelf_credits/door.py", _SW + "shelf_credits/due.py"
_PROMISE = "checkout-api/checkout_api/shelf_promise/take.py"
_BOOK = _LS + "shelf_books/book.py"
_DATE = 'date_of(message.get("bb")) or lot["bb"]'
_SEEN = '            seen.add(pick["msg"])\n'
_DROP = '''            conn.execute("INSERT OR IGNORE INTO drops VALUES (?, ?, ?, ?)", ('''
_NOW = '    grp, promise, marked = product["grp"], days[product["grp"]], 1 if message.get("marked") else 0\n'


def earlier(what):
    """What the released code took from the earlier line, one thing at a time."""
    return _NOW + '''    if message.get("again"):
        %s = conn.execute("SELECT %s FROM lines WHERE id = ?", (message["again"],)).fetchone()[0]
''' % (what, {"marked": "marked", "promise": "promise_days"}[what])


def more(line):
    """One more line behind the parts of a line."""
    return _SEEN + "        " + line + "\n"


_NEAR = 'picks.execute("SELECT bb FROM scans WHERE line = ? AND parcel = ?", (line["id"], parcel))'
CODE = [
    ("the date of the old scanners is not read", _TAKE, '("%Y-%m-%d", "%d-%m-%y")', '("%Y-%m-%d",)'),
    ("the old scanners are believed only where their date is the later one", _TAKE, _DATE,
     '(max(date_of(message.get("bb")), lot["bb"]) if (message.get("bb") or "")[2:3] == "-" and date_of(message.get("bb")) '
     'else date_of(message.get("bb")) or lot["bb"])'),
    ("a part of a line is rounded up to all of it", _DUE, "    return cents\n",
     '    every = sum(r["cents"] for r in (lines.execute("SELECT cents FROM lines WHERE id = ?", (one["line"],)).fetchone() '
     'for one in found))\n    return every if cents else 0\n'),
    ("a further credit for a parcel is booked twice over", _BOOK,
     '"credit", row["id"], row["order_no"], -row["cents"], day))',
     '"credit", row["id"], row["order_no"], -row["cents"] * (2 if row["corrects"] else 1), day))'),
    ("the nearer of the pack and the lot", _TAKE, _DATE, 'min(date_of(message.get("bb")) or lot["bb"], lot["bb"])'),
    ("a date that cannot be read is an old one", _TAKE, _DATE, 'date_of(message.get("bb")) or "2000-01-01"'),
    ("only the door leaves a parcel", _DOOR, 'if message["result"] != "nobody":', 'if message["result"] == "door":'),
    ("nobody home is a drop until the parcel is handed over", _DOOR,
     'if message["result"] != "nobody":  # the parcel went back into the van\n' + _DROP,
     'if True:\n            conn.execute("DELETE FROM drops WHERE msg IN (SELECT msg FROM doors WHERE result = \'nobody\') '
     'AND parcel = ?", (message["parcel"],))\n' + _DROP),
    ("a message that comes again moves the day", _DOOR, "INSERT OR IGNORE INTO drops", "INSERT OR REPLACE INTO drops"),
    ("a near pick pays the whole line", _DUE, _SEEN,
     more('if len(seen) > 1 and any(days_left(p["bb"], day) < line["promise_days"] for p in %s):\n'
          '                cents, seen = cents + line["cents"] - sum(line["unit_cents"] * p["packs"] for p in picks.execute('
          '"SELECT bb, packs FROM scans WHERE line = ? AND parcel = ?", (line["id"], parcel)) if days_left(p["bb"], day) < '
          'line["promise_days"]), set(seen)' % _NEAR)),
    ("two far picks are paid", _DUE, "    return cents\n",
     '    if not cents and len(found) == 1 and picks.execute("SELECT COUNT(*) FROM scans WHERE parcel = ? AND bb > \'2026-04-10\'", '
     '(parcel,)).fetchone()[0] > 1:\n        cents = 1\n    return cents\n'),
    ("a pick that is sent again is paid again", _DUE, 'pick["msg"] not in seen and ', ""),
    ("what support paid is paid again", _DUE, '"SELECT 1 FROM by_hand WHERE line = ?"', '"SELECT 1 FROM by_hand WHERE line != ?"'),
    ("the mark of the earlier line", _PROMISE, _NOW, earlier("marked")),
    ("the promise of the earlier line", _PROMISE, _NOW, earlier("promise")),
    ("one credit for an order", _BOOK, "ref = ? AND kind = 'credit'\", (row[\"id\"],)",
     "order_no = ? AND kind = 'credit'\", (row[\"order_no\"],)"),
    ("a second entry of nothing", _BOOK,
     '            made.append(add(conn, row["hall"], "credit", row["id"], row["order_no"], -row["cents"], day))\n',
     '            made.append(add(conn, row["hall"], "credit", row["id"], row["order_no"], -row["cents"], day))\n'
     '            add(conn, row["hall"], "correction", row["id"], row["order_no"], 0, day)\n'),
    ("one write-off for an order", _BOOK, "ref = ? AND kind = 'written_off'\", (off[\"credit\"],)",
     "order_no = ? AND kind = 'written_off'\", (off[\"order_no\"],)"),
    ("one claim for a delivery note", _LS + "shelf_claims/claim.py", 'WHERE arrival = ?", (row["arrival"],)',
     'WHERE note = ?", (row["note"],)'),
    ("the waste of a day is added up", _LS + "shelf_waste/count.py", '    last = {row["lot"]: row for row in rows}\n',
     '    last = {}\n    for row in rows:\n        packs = last[row["lot"]]["packs"] if row["lot"] in last else 0\n'
     '        last[row["lot"]] = {"hall": row["hall"], "packs": row["packs"] + packs}\n'),
]
