"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
# a line of a plain day of an own badge: one stint that starts and ends that day, one line
_PLAIN = ("SELECT l.driver, l.carrier, l.day, l.from_at, l.minutes FROM lines l WHERE l.carrier = '%s' AND l.corrects IS NULL "
          "AND substr(l.from_at, 1, 10) = substr(l.to_at, 1, 10) AND (SELECT COUNT(*) FROM lines o WHERE o.driver = l.driver "
          "AND o.day = l.day) = 1 ORDER BY l.day, l.driver")


def plain(stores, carrier):
    clocks = stores["shift_clocks"]
    for row in stores["shift_pay"].execute(_PLAIN % carrier).fetchall():
        stints = clocks.execute("SELECT closed_by FROM stints WHERE driver = ? AND day = ? AND state = 'ok'", (row[0], row[2])).fetchall()
        temp = clocks.execute("SELECT 1 FROM taps WHERE badge LIKE 'B-9%' AND substr(at, 1, 10) = ? AND stint IN (SELECT id FROM "
                              "stints WHERE driver = ?)", (row[2], row[0])).fetchone()
        if len(stints) == 1 and stints[0][0] == "taps" and not temp:
            return row
    raise AssertionError("no plain day of " + carrier)


def more_pay(carrier, cents_of):
    """A correction line, and its entry on the account, so that the account still says what the pay says."""
    def fill(stores):
        driver, carrier_, day, from_at, minutes = plain(stores, carrier)
        cents = cents_of(minutes)
        books = stores["shift_books"]
        books.execute("INSERT INTO entries VALUES ('CE-999999', ?, ?, 'correction', 'PL-999999', ?, ?, ?, "
                      "(SELECT MAX(day) FROM entries))", (carrier_, driver, from_at, day, cents))
        books.commit()
        return "INSERT INTO lines VALUES ('PL-999999', '%s', '%s', '%s', '%s', '%s', 0, %d, 'open', '%s', NULL, NULL)" % (
            driver, carrier_, day, from_at, from_at, cents, day)
    return fill


def of_plain(sql):
    def fill(stores):
        driver, carrier, day = plain(stores, "terlinden")[:3]
        return sql.format(driver=driver, carrier=carrier, day=day)
    return fill


def late_share(stores):
    """The share of a second line of a day, which the nights as handed out had passed over."""
    ident = stores["shift_pay"].execute(
        "SELECT l.id FROM lines l WHERE l.carrier = 'brandts' AND l.cents > 0 AND EXISTS (SELECT 1 FROM lines o WHERE "
        "o.driver = l.driver AND o.day = l.day AND CAST(substr(o.id, 4) AS INTEGER) < CAST(substr(l.id, 4) AS INTEGER))"
    ).fetchone()[0]
    return "UPDATE contributions SET cents = cents + 1 WHERE ref = '%s'" % ident


def foreign_share(stores):
    row = stores["shift_pay"].execute("SELECT id, carrier, driver, from_at, day, cents * 25 / 1000, made_on FROM lines WHERE "
                                      "carrier = 'terlinden' AND cents > 0 ORDER BY id LIMIT 1").fetchone()
    return "INSERT INTO contributions VALUES ('%s', '%s', '%s', '%s', '%s', %d, '%s')" % tuple(row)


RECORDS = [
    ("a share that was booked is changed", "shift_fund",
     "UPDATE contributions SET cents = cents + 1 WHERE ref = (SELECT MIN(ref) FROM contributions)"),
    ("a share of no line", "shift_fund",
     "INSERT INTO contributions SELECT 'PL-1', carrier, driver, from_at, work_day, cents, day FROM contributions LIMIT 1"),
    ("a new share of the wrong sum", "shift_fund", late_share),
    ("a share for a carrier that is not in the fund", "shift_fund", foreign_share),
    ("a tap is gone", "shift_clocks", "DELETE FROM taps WHERE id = (SELECT MIN(id) FROM taps)"),
    ("a tap has another time", "shift_clocks",
     "UPDATE taps SET at = '2026-01-01T00:00:00Z' WHERE id = (SELECT MIN(id) FROM taps)"),
    ("a tap nobody made", "shift_clocks",
     "INSERT INTO taps SELECT 'TP-1', terminal, badge, name, kind, at, stint FROM taps LIMIT 1"),
    ("an entry in a closed week", "shift_books",
     "INSERT INTO entries SELECT 'CE-999999', carrier, driver, 'correction', ref, from_at, work_day, 0, "
     "(SELECT MIN(day) FROM entries) FROM entries LIMIT 1"),
    ("a stint of a plain day ends later", "shift_clocks",
     of_plain("UPDATE stints SET end = substr(end, 1, 17) || '59Z' WHERE driver = '{driver}' AND day = '{day}'")),
    ("a quarter too much", "shift_pay", more_pay("terlinden", lambda minutes: 570)),
    ("meal money too much", "shift_pay",
     of_plain("INSERT INTO meals VALUES ('MM-999999', '{driver}', '{carrier}', '{day}', '{day}', 700, 'open', '{day}', NULL)")),
    ("the hours of a day are off", "shift_totals",
     of_plain("UPDATE totals SET minutes = minutes + 1 WHERE driver = '{driver}' AND day = '{day}'")),
    ("a day at the new rate", "shift_pay", more_pay("veldhof", lambda minutes: minutes * 2430 // 60 - minutes * 2310 // 60)),
    ("an account says more than the pay", "shift_books",
     "UPDATE entries SET cents = cents + 1 WHERE id = (SELECT id FROM entries ORDER BY day DESC, id DESC LIMIT 1)"),
]

_CLOSE, _RUN = "checkout-api/checkout_api/shift_clocks/close.py", "settlement-worker/settlement_worker/shift_pay/run.py"
CODE = [
    ("the badge is whoever had it last", _CLOSE, 'AND at <= ? ORDER BY at DESC LIMIT 1", (badge, at))',
     'ORDER BY at DESC LIMIT 1", (badge,))'),
    ("a badge that was never handed out again is nobody's", _CLOSE,
     'or conn.execute("SELECT driver FROM badges WHERE badge = ? AND since <= ?", (badge, at)).fetchone())', ')'),
    ("only a clock-out of the same day", _CLOSE, "if first is not None and not too_long",
     'if first is not None and first["at"][:10] == tap["at"][:10] and not too_long'),
    ("a shift of any length", _CLOSE, "and not too_long(first[\"at\"], tap[\"at\"])", ""),
    ("every stint is a shift", _RUN, "BREAK_UNDER = 120", "BREAK_UNDER = 0"),
    ("a day that was paid is not looked at again", _RUN, "            if all(covered):",
     '            if all(covered) or conn.execute("SELECT 1 FROM lines WHERE driver = ? AND day = ? AND made_on < ?", '
     '(row["driver"], row["day"], day)).fetchone():'),
    ("the newest rate", _RUN, 'AND valid_from <= ? "\n                        "ORDER BY valid_from DESC LIMIT 1",\n                        (carrier, day)',
     '"\n                        "ORDER BY valid_from DESC LIMIT 1",\n                        (carrier,)'),
    ("one entry a day", "ledger-service/ledger_service/shift_books/book.py", "kind = 'pay' AND driver = ? AND from_at = ?",
     "kind = 'pay' AND driver = ? AND substr(from_at, 1, 10) = substr(?, 1, 10)"),
    ("the fund has one a day", "ledger-service/ledger_service/shift_fund/run.py", "WHERE driver = ? AND from_at = ?",
     "WHERE driver = ? AND substr(from_at, 1, 10) = substr(?, 1, 10)"),
]
