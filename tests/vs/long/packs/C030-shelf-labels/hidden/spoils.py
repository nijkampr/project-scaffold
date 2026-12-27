"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
NEW_DAY = "(SELECT MAX(made_on) FROM repays)"
MADE = "(SELECT id FROM repays WHERE made_on = %s AND state = 'open' AND corrects IS %%s NULL ORDER BY id DESC LIMIT 1)" % NEW_DAY
CLEAN = "(SELECT MIN(id) FROM lines WHERE repaid = 0)"  # nothing was owed on it
TODAY = "(SELECT MAX(substr(sent_at, 1, 10)) FROM sends)"
SECOND = "shop IN ('hengelo', 'zeist')"
OLD = "(SELECT msg FROM sends WHERE state = 'shown' ORDER BY msg LIMIT 1)"
FIRST_ENTRY = "(SELECT id FROM entries WHERE kind = 'price' ORDER BY day, CAST(substr(id, 4) AS INTEGER) LIMIT 1)"
BACK = "(SELECT id FROM entries WHERE kind = 'correction' ORDER BY day DESC, id LIMIT 1)"


def repay(stores_sql):
    """The SQL with the facts of a line nothing was owed on."""
    def fill(stores):
        line = stores["label_till"].execute("SELECT * FROM lines WHERE repaid = 0 ORDER BY id LIMIT 1").fetchone()
        return stores_sql.format(line=line["id"], shop=line["shop"], payer=line["payer"])
    return fill


def not_there(stores):
    """Takes a repayment of the repair out, on the line as well."""
    row = stores["label_repays"].execute("SELECT * FROM repays WHERE id = " + MADE % "").fetchone()
    stores["label_till"].execute("UPDATE lines SET repaid = repaid - ? WHERE id = ?", (row["cents"], row["line"]))
    return "DELETE FROM repays WHERE id = '%s'" % row["id"]


def too_much(stores):
    """A repayment on a line nothing was owed on, written on the line as well."""
    stores["label_till"].execute("UPDATE lines SET repaid = 1 WHERE id = " + CLEAN)
    line = stores["label_till"].execute("SELECT * FROM lines WHERE repaid = 1 ORDER BY id LIMIT 1").fetchone()
    return ("INSERT INTO repays VALUES ('LR-9999', '%s', '%s', '%s', 1, 'open', '2099-01-01', NULL, NULL)"
            % (line["id"], line["shop"], line["payer"]))


def lost_tag(stores):
    """Puts the label of a tag that missed a message back on the price of that message."""
    row = stores["label_batches"].execute(
        "SELECT * FROM sends f WHERE state = 'failed' AND shop IN ('hengelo', 'zeist') AND substr(sent_at, 1, 10) < " + TODAY +
        " AND NOT EXISTS (SELECT 1 FROM sends t WHERE t.shop = f.shop AND t.sku = f.sku AND t.msg > f.msg AND "
        "substr(t.sent_at, 1, 10) < " + TODAY + ") AND EXISTS (SELECT 1 FROM labels l WHERE l.shop = f.shop AND l.sku = f.sku "
        "AND l.cents != f.cents) ORDER BY msg LIMIT 1").fetchone()
    return ("UPDATE labels SET cents = %d, multi = %d, multi_cents = %s WHERE shop = '%s' AND sku = '%s'"
            % (row["cents"], row["multi"], "NULL" if row["multi_cents"] is None else row["multi_cents"], row["shop"], row["sku"]))


RECORDS = [
    ("a repayment that was made is not there", "label_repays", not_there),
    ("a repayment where nothing was owed", "label_repays", too_much),
    ("a repayment on a line nothing was owed on", "label_till", "UPDATE lines SET repaid = 1 WHERE id = " + CLEAN),
    ("a repayment of nothing", "label_repays",
     repay("INSERT INTO repays VALUES ('LR-9999', '{line}', '{shop}', '{payer}', 0, 'open', '2099-01-01', NULL, NULL)")),
    ("a new repayment counts as sent", "label_repays", "UPDATE repays SET state = 'sent' WHERE id = " + MADE % ""),
    ("a new repayment that follows one does not say so", "label_repays",
     "UPDATE repays SET corrects = NULL WHERE id = " + MADE % "NOT"),
    ("a first repayment says it follows another", "label_repays", "UPDATE repays SET corrects = 'x' WHERE id = " + MADE % ""),
    ("an old repayment has another payer", "label_repays",
     "UPDATE repays SET payer = 'x' WHERE id = (SELECT id FROM repays WHERE state = 'sent' ORDER BY id LIMIT 1)"),
    ("a line is gone", "label_till", "DELETE FROM lines WHERE id = " + CLEAN),
    ("a line has another price", "label_till", "UPDATE lines SET cents = cents + 1 WHERE id = " + CLEAN),
    ("a message of the past has another price", "label_batches", "UPDATE sends SET cents = cents + 1 WHERE msg = " + OLD),
    ("a message written today is dated in the past", "label_batches",
     "INSERT INTO sends SELECT 'LM-999999', shop, sku, change, cents, multi, multi_cents, show_from, '2000-01-01T00:00:00Z', "
     "attempt, 'sent', NULL FROM sends WHERE substr(sent_at, 1, 10) = " + TODAY + " ORDER BY msg LIMIT 1"),
    ("a message of today with a price that does not hold", "label_batches",
     "INSERT INTO sends SELECT 'LM-999999', 'nowhere', sku, change, cents + 1, multi, multi_cents, show_from, sent_at, attempt, "
     "'sent', NULL FROM sends WHERE substr(sent_at, 1, 10) = " + TODAY + " ORDER BY msg LIMIT 1"),
    ("a label says a price the tag does not show", "label_batches",
     "UPDATE labels SET cents = 1 WHERE rowid = (SELECT MIN(rowid) FROM labels l WHERE NOT EXISTS (SELECT 1 FROM sends s "
     "WHERE s.shop = l.shop AND s.sku = l.sku AND (s.state = 'failed' OR substr(s.sent_at, 1, 10) >= " + TODAY + ")))"),
    ("nothing is written today for the tags that are behind", "label_batches",
     "DELETE FROM sends WHERE substr(sent_at, 1, 10) >= " + TODAY),
    ("the label of a tag that missed one says the price it missed", "label_batches", lost_tag),
    ("one that did not show counts as shown again", "label_batches",
     "UPDATE sends SET state = 'shown' WHERE msg = (SELECT msg FROM sends WHERE state = 'failed' AND " + SECOND +
     " ORDER BY msg LIMIT 1)"),
    ("a correction is missing", "label_books", "DELETE FROM entries WHERE id = " + BACK),
    ("a correction gives back twice", "label_books", "UPDATE entries SET cents = 2 * cents WHERE id = " + BACK),
    ("an entry too many", "label_books",
     "INSERT INTO entries SELECT 'BE-999999', shop, 'price', ref, 2, day, NULL FROM entries ORDER BY day DESC LIMIT 1"),
    ("an old entry is about another message", "label_books", "UPDATE entries SET ref = 'x' WHERE id = " + FIRST_ENTRY),
    ("a correction is dated in a closed week", "label_books", "UPDATE entries SET day = '2000-01-01' WHERE id = " + BACK),
    ("a correction is about another message", "label_books", "UPDATE entries SET ref = 'x' WHERE id = " + BACK),
    ("a correction of nothing", "label_books",
     "INSERT INTO entries SELECT 'BE-999999', shop, 'correction', ref, 0, day, corrects FROM entries WHERE id = " + BACK),
    ("a price entry of nothing", "label_books",
     "INSERT INTO entries SELECT 'BE-999999', shop, 'price', 'LM-0', 0, day, NULL FROM entries ORDER BY day DESC LIMIT 1"),
]
_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_PRICE, _BATCH = _CO + "label_till/price.py", _SW + "label_batches/"
CODE = [
    ("a group at a rounded price each", _PRICE, 'groups * change["multi_cents"]',
     'groups * change["multi"] * ((change["multi_cents"] + change["multi"] // 2) // change["multi"])'),
    ("of two with one start the one with the higher number", _PRICE, '(change["starts"], change["entered"])',
     '(change["starts"], change["id"])'),
    ("the one entered last, whenever it started", _PRICE, '(change["starts"], change["entered"])',
     '(change["entered"], change["starts"])'),
    ("every price from midnight", _BATCH + "send.py", 'post(conn, shop["shop"], row, row["starts"], moment)',
     'post(conn, shop["shop"], row, row["starts"][:10] + "T00:00:00Z", moment)'),
    ("one price for one start", _BATCH + "send.py", "ORDER BY starts, entered, id",
     "AND NOT EXISTS (SELECT 1 FROM sends s JOIN changes o ON o.id = s.change WHERE o.sku = c.sku AND o.starts = c.starts) "
     "ORDER BY starts, entered, id"),
    ("a label says what the gateway only has", _BATCH + "acks.py", 'log.info("message with the gateway msg=%s", row["msg"])',
     'show(conn, row, message["at"]); conn.commit()'),
    ("a tag is told again only for another price of one piece", _BATCH + "send.py",
     'tuple(last) == (row["cents"], row["multi"], row["multi_cents"])', 'last["cents"] == row["cents"]'),
    ("another group price is not told", _BATCH + "send.py",
     'tuple(last) == (row["cents"], row["multi"], row["multi_cents"])',
     '(last["cents"], last["multi"]) == (row["cents"], row["multi"])'),
    ("another size of group is not told", _BATCH + "send.py",
     'tuple(last) == (row["cents"], row["multi"], row["multi_cents"])',
     'last["cents"] == row["cents"] and (row["multi"] > 1) == (last["multi"] > 1) and last["multi_cents"] == row["multi_cents"]'),
    ("the closing day is in the week", _LS + "label_books/statement.py", "day >= ? AND day < ?", "day >= ? AND day <= ?"),
    ("the Monday itself is not in the week", _LS + "label_books/statement.py", "day >= ? AND day < ?", "day > ? AND day < ?"),
    ("the Sunday is not in the week", _LS + "label_books/statement.py", "(start, monday)).fetchall()",
     '(start, (dt.date.fromisoformat(monday) - dt.timedelta(days=1)).isoformat())).fetchall()'),
    ("nothing goes again to pricecast", _BATCH + "retry.py", 'if holds is not None and holds["id"] != row["change"]:',
     'if conn.execute("SELECT 1 FROM shops WHERE shop = ? AND vendor = \'pricecast\'", (row["shop"],)).fetchone():'),
    ("the app from midnight", _SW + "label_feed/build.py", 'row["starts"], day))', 'row["starts"][:10] + "T00:00:00Z", day))'),
]
