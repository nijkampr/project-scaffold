"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
IN = "checkout-api/checkout_api/age_door/intake.py"
CN = "checkout-api/checkout_api/age_counter/counter.py"
STANDS = 'return bool(had) and (had["by"] == "desk" or had["by"] != "close" and message["at"] <= had["at"])'
STOP = '"SELECT id FROM drops WHERE customer = ? AND door = ? AND round = ? AND day = ? "'
AT_COUNTER = 'if had and (had["by"] == "desk" or had["by"] != "close" and message["at"] <= had["at"]):'


def extra_entry(stores):
    """An entry more for a refund of an order that came in two vans."""
    refunds, books = stores["age_refunds"], stores["age_books"]
    for ident, order in refunds.execute("SELECT id, order_no FROM refunds WHERE order_no IN (SELECT order_no FROM drops "
                                        "GROUP BY order_no HAVING COUNT(*) > 1) ORDER BY id"):
        row = books.execute("SELECT shop FROM entries WHERE ref = ?", (ident,)).fetchone()
        if row:
            return row[0], ident, order
    raise SystemExit("no order with two vans")


def one_more(cents, shop=None):
    def fill(stores):
        own, ident, order = extra_entry(stores)
        return "INSERT INTO entries VALUES ('AE-999999', '%s', 'correction', '%s', '%s', %d, '2026-01-01', NULL)" % (
            shop or own, ident, order, cents)
    return fill


def quiet(stores, state):
    """A refund in that state of a drop that no fault touched and no check of the repair looks at."""
    refunds, door = stores["age_refunds"], stores["age_door"]
    judged = {r[0] for r in door.execute("SELECT drop_id FROM checks WHERE by IN ('close', 'desk')")}
    other = {r[0] for r in refunds.execute("SELECT id FROM drops WHERE order_no IN (SELECT order_no FROM drops GROUP BY "
                                           "order_no HAVING COUNT(*) > 1) UNION SELECT drop_id FROM items WHERE min_age = 0 "
                                           "OR min_age IS NULL OR aisle = 'household'")}
    first = min(r[0] for r in refunds.execute("SELECT made_on FROM refunds"))
    for ident, drop in refunds.execute("SELECT id, drop_id FROM refunds WHERE state = ? AND made_on <= date(?, '+1 day') "
                                       "ORDER BY made_on, id", (state, first)).fetchall() if state == "sent" else \
            refunds.execute("SELECT id, drop_id FROM refunds WHERE state = ? ORDER BY made_on DESC, id DESC", (state,)).fetchall():
        if drop not in judged | other:
            return ident
    raise SystemExit("no quiet refund that is " + state)


def on(state, sql):
    """sql with the id of such a refund in place of {ref}."""
    return lambda stores: sql.replace("{ref}", "'%s'" % quiet(stores, state))


def new_refund(cents, state):
    return on("sent", "INSERT INTO refunds SELECT 'AR-999999', drop_id, order_no, %d, '%s', made_on, NULL FROM refunds "
                      "WHERE id = {ref}" % (cents, state))


def charged_afterwards(stores):
    drop = stores["age_door"].execute("SELECT drop_id FROM checks WHERE result = 'ok' AND by != 'close' ORDER BY drop_id").fetchone()[0]
    return ("INSERT INTO charges SELECT 'AF-999999', '%s', order_no, customer, cents, day, 'waived', NULL FROM charges LIMIT 1"
            % drop)


def entry_gone(stores):
    return "DELETE FROM entries WHERE ref = '%s'" % quiet(stores, "sent")


def two_vans_check(stores):
    """The door of an old drop of an order in two vans says the other thing."""
    orders = {r[0] for r in stores["age_refunds"].execute("SELECT order_no FROM drops GROUP BY order_no HAVING COUNT(*) > 1")}
    door = stores["age_door"]
    charged = {r[0] for r in stores["age_fees"].execute("SELECT customer FROM charges")}
    for ident, order, customer in door.execute("SELECT id, order_no, customer FROM drops ORDER BY day, id"):
        if order in orders and customer not in charged:
            return "UPDATE checks SET result = CASE result WHEN 'ok' THEN 'refused' ELSE 'ok' END WHERE drop_id = '%s'" % ident
    raise SystemExit("no drop for it")


def given_more(stores):
    refunds = stores["age_refunds"]
    ident = refunds.execute("SELECT id FROM drops WHERE order_no IN (SELECT order_no FROM drops GROUP BY order_no HAVING "
                            "COUNT(*) > 1) AND id NOT IN (SELECT drop_id FROM till) ORDER BY id LIMIT 1").fetchone()[0]
    return "INSERT INTO till VALUES ('%s', 1, '2026-01-01', 'x')" % ident


WAIVED = "(SELECT id FROM charges WHERE state = 'waived' ORDER BY id LIMIT 1)"
FILED = ("(SELECT id FROM claims WHERE state = 'filed' AND id NOT IN (SELECT claim FROM corrections) ORDER BY id LIMIT 1)")
CLAIM = "(SELECT id FROM claims WHERE state = 'open' ORDER BY id LIMIT 1)"

RECORDS = [
    ("an entry of the books is gone", "age_books", entry_gone),
    ("an entry gets another day", "age_books", "UPDATE entries SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM entries)"),
    ("a refund that was sent is rewritten", "age_refunds", on("sent", "UPDATE refunds SET cents = cents + 1 WHERE id = {ref}")),
    ("a new refund counts as sent", "age_refunds", new_refund(1, "sent")),
    ("a refund of nothing", "age_refunds", on("open", "UPDATE refunds SET cents = 0 WHERE id = {ref}")),
    ("money is taken back that was not paid out", "age_refunds",
     on("open", "INSERT INTO recoveries SELECT id, 1, made_on, 'x' FROM refunds WHERE id = {ref}")),
    ("more is taken back than was sent", "age_refunds",
     on("sent", "INSERT INTO recoveries SELECT id, cents + 1, made_on, 'x' FROM refunds WHERE id = {ref}")),
    ("a customer is charged afterwards", "age_fees", charged_afterwards),
    ("a charge is paid back that was never collected", "age_fees",
     "INSERT INTO repayments SELECT id, cents, day, 'x' FROM charges WHERE id = " + WAIVED),
    ("a check for a drop nobody was at", "age_door", "INSERT INTO checks VALUES ('DL-0', 'ok', '2026-01-01T00:00:00Z', 'HM-0')"),
    ("what the desk wrote gets another time", "age_door", "UPDATE checks SET at = 'x' WHERE by = 'desk'"),
    ("the books charge a shop more than was given", "age_books", one_more(-1)),
    ("an entry is on the account of another shop", "age_books", one_more(0, "x")),
    ("a door says the other thing", "age_door", two_vans_check),
    ("a customer has a cent too much", "age_refunds", given_more),
    ("a charge for a refused visit is waived", "age_fees",
     "UPDATE charges SET state = 'waived' WHERE id = (SELECT MIN(id) FROM charges WHERE state = 'open')"),
    ("a filed claim is rewritten", "age_duty",
     "UPDATE claims SET cents = cents + 1 WHERE id = " + FILED + "; INSERT INTO corrections SELECT id, -1, day, 'x' FROM claims "
     "WHERE cents > 0 AND state = 'filed' AND id NOT IN (SELECT claim FROM corrections) ORDER BY id LIMIT 1"),
    ("an open claim is corrected beside its row", "age_duty",
     "INSERT INTO corrections SELECT id, 0, day, 'x' FROM claims WHERE id = " + CLAIM),
    ("an open claim is a cent off", "age_duty", "UPDATE claims SET cents = cents + 1 WHERE id = " + CLAIM),
]
CODE = [
    ("a check is for the drop of the message only", IN, "for ident in stop_of(conn, drop):", 'for ident in [drop["id"]]:'),
    ("a check covers everybody at that door", IN, STOP,
     '"SELECT id FROM drops WHERE ? > \'\' AND door = ? AND ? > \'\' AND day = ? "'),
    ("a check covers other days too", IN, STOP,
     '"SELECT id FROM drops WHERE customer = ? AND door = ? AND round = ? AND ? > \'\' "'),
    ("an ok is never taken back", IN, STANDS,
     'return bool(had) and (had["by"] == "desk" or had["by"] != "close" and (had["result"] == "ok" or message["at"] <= had["at"]))'),
    ("what arrives last counts", IN, STANDS, 'return bool(had) and had["by"] == "desk"'),
    ("what the desk wrote is overwritten", IN, STANDS, 'return bool(had) and had["by"] != "close" and message["at"] <= had["at"]'),
    ("a later answer is for one drop", IN, "if stands(had, message):",
     'if stands(had, message) or had and ident != message["drop"]:'),
    ("the first answer at the counter stands", CN, AT_COUNTER, 'if had and had["by"] != "close":'),
    ("the counter overwrites the desk", CN, AT_COUNTER, 'if had and had["by"] != "close" and message["at"] <= had["at"]:'),
    ("the run goes by the aisle", "settlement-worker/settlement_worker/age_refunds/run.py",
     "AND (min_age > 0 OR min_age IS NULL AND aisle", "AND (aisle"),
    ("an order is booked once", "ledger-service/ledger_service/age_books/book.py",
     "kind = 'refund' AND ref = ?\", (row[\"id\"],)", "kind = 'refund' AND order_no = ?\", (row[\"order_no\"],)"),
    ("millilitres count as centilitres", "ledger-service/ledger_service/age_duty/claim.py",
     'per = 1000 if row["unit"] == "ml" else 100', "per = 100"),
]
