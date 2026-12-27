"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def sql(store, query, statement):
    """A statement on one store, filled with the row of a query on the stores."""
    def fill(stores):
        row = stores[store].execute(query).fetchone()
        return statement.format(*["'%s'" % x for x in row])
    return fill


def temp_line(stores):
    """An open line of somebody who came through an agency since HR writes contracts, back on our own payroll."""
    ident = stores["piece_remit"].execute(
        "SELECT l.id FROM lines l JOIN contracts c ON c.picker = l.picker WHERE c.agency IS NOT NULL AND l.state = 'open' "
        "AND l.cents != 0 ORDER BY l.id LIMIT 1").fetchone()[0]
    return "UPDATE lines SET payee = 'payroll' WHERE id = '%s'" % ident


def correction_line(stores):
    """The line of a correction, a cent too much."""
    slips = [r[0] for r in stores["piece_pay"].execute("SELECT id FROM slips WHERE corrects IS NOT NULL ORDER BY id")]
    ident = stores["piece_remit"].execute("SELECT id FROM lines WHERE slip IN (%s) ORDER BY id LIMIT 1" % ", ".join(
        "'%s'" % x for x in slips)).fetchone()[0]
    return "UPDATE lines SET cents = cents + 1 WHERE id = '%s'" % ident


# a shift of the first day, when nothing was the matter yet
_QUIET = ("SELECT picker, day, id FROM slips WHERE corrects IS NULL ORDER BY day, CAST(substr(id, 4) AS INTEGER) LIMIT 1")
_CORRECTED = "SELECT picker, day, corrects FROM slips WHERE corrects IS NOT NULL ORDER BY id LIMIT 1"
_SLIP = "INSERT INTO slips VALUES ('%s', {0}, {1}, 0, 0, %d, 'open', '2026-01-01', NULL, {2});"

RECORDS = [
    ("the till counts for nothing", "piece_pay", "DELETE FROM by_hand"),
    ("a line of a correction is off", "piece_remit", correction_line),
    ("a pick in another zone than it was", "piece_scans",
     "UPDATE picks SET zone = 'dry' WHERE msg = (SELECT MIN(msg) FROM picks WHERE zone = 'frozen')"),
    ("a report charged to nobody", "piece_door", "UPDATE errors SET picker = 'PK-0' WHERE id = (SELECT MIN(id) FROM errors)"),
    ("a new picker is back on our payroll", "piece_remit", temp_line),
    ("a supplement of another amount", "piece_books",
     "UPDATE supplements SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM supplements)"),
    ("a supplement misses a shift", "piece_books",
     "DELETE FROM stated WHERE rowid = (SELECT MIN(rowid) FROM stated WHERE statement LIKE 'SU-%' AND cents != 0)"),
    ("a pick has other pieces", "piece_scans", "UPDATE picks SET pieces = pieces + 1 WHERE msg = (SELECT MIN(msg) FROM picks)"),
    ("a shift nobody worked", "piece_scans",
     "INSERT INTO shifts VALUES ('SH-X', 'PK-1', '2026-01-01', 'dry', '2026-01-01T06:00:00Z')"),
    ("a correction of nothing", "piece_pay", sql("piece_pay", _CORRECTED, _SLIP % ("PS-999999", 0))),
    ("a shift that was right gets two corrections", "piece_pay",
     sql("piece_pay", _QUIET, _SLIP % ("PS-999998", 100) + _SLIP % ("PS-999999", -100))),
    ("a shift that was right gets a line more", "piece_remit",
     sql("piece_pay", _QUIET, "INSERT INTO lines VALUES ('PL-999999', 'PS-0', {0}, {1}, 'payroll', 5, 'open', '2026-01-01', "
                              "NULL, NULL)")),
    ("a point with somebody else", "piece_praise",
     "UPDATE points SET picker = 'PK-0' WHERE rowid = (SELECT MIN(rowid) FROM points)"),
    ("a shift starts in another zone", "piece_scans", "UPDATE shifts SET zone = 'x' WHERE id = (SELECT MIN(id) FROM shifts)"),
]
_CO, _SW = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/"
_MOVE = "UPDATE shifts SET zone = ? WHERE id = ? AND at < ?"
_PICK = "SELECT picker FROM picks WHERE order_no = ? AND line = ?"
_ROUTE = _SW + "piece_remit/route.py"
_AMOUNTS = _SW + "piece_pay/amounts.py"
CODE = [
    ("a pick in the zone of the first badge", _CO + "piece_scans/intake.py", _MOVE, _MOVE.replace("id = ?", "id != ?")),
    ("a badge moves everybody", _CO + "piece_scans/intake.py", _MOVE, _MOVE.replace("id = ?", "? IS NOT NULL")),
    ("a report for who closed the tote", _CO + "piece_door/intake.py", "if pick:", "if False:"),
    ("the line of any order", _CO + "piece_door/intake.py", _PICK, _PICK.replace("order_no = ?", "? IS NOT NULL")),
    ("the ceiling before what was reported", _AMOUNTS, "max(0, min(over, rules[\"cap\"]))",
     "max(0, min(points - rules[\"norm\"], rules[\"cap\"]) - errors * rules[\"penalty\"])"),
    ("a pay below nothing", _AMOUNTS, "max(0, min(over, rules[\"cap\"]))", "min(over, rules[\"cap\"])"),
    ("a contract from the day after", _ROUTE, "from_day <= ?", "from_day < ?"),
    ("a contract without its last day", _ROUTE, "to_day >= ?", "to_day > ?"),
    ("a contract that never ends", _ROUTE, "to_day >= ?", "? IS NOT NULL"),
    ("a contract of our own counts for nothing", _ROUTE, "if contract:", "if contract and contract[\"agency\"]:"),
    ("the contract of anybody", _ROUTE, "picker = ? AND from_day", "? IS NOT NULL AND from_day"),
    ("a week with the Monday after it", "ledger-service/ledger_service/piece_books/statement.py", "timedelta(days=6)",
     "timedelta(days=7)"),
    ("a point for who closed the tote", _SW + "piece_praise/run.py", "pick[\"picker\"]", "tote[\"picker\"]"),
    ("a filler moves at every gate", _SW + "piece_fill/intake.py", "INSERT OR IGNORE INTO shifts",
     "INSERT OR REPLACE INTO shifts"),
]
