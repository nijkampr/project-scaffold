"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def rows(conn, sql):
    return [tuple(row) for row in conn.execute(sql)]


def orders(stores):
    """Orders of each sort, told apart in the stores as the repair leaves them."""
    close, debits = stores["fee_close"], stores["fee_debits"]
    fed = dict(rows(stores["fee_statements"], "SELECT order_no, cents FROM feed"))
    fees = {order: (cents, waiver, day) for order, cents, waiver, day in rows(close, "SELECT * FROM fees")}
    vans = {r[0] for r in rows(debits, "SELECT order_no FROM deliveries GROUP BY order_no HAVING COUNT(*) > 1")}
    door = {r[0] for r in rows(debits, "SELECT order_no FROM door")}
    states = {}
    for order, state in rows(debits, "SELECT order_no, state FROM charges ORDER BY id"):
        states.setdefault(order, []).append(state)
    given = {r[0] for r in rows(debits, "SELECT charge FROM credits")}
    ids = dict((r[0], r[1]) for r in rows(debits, "SELECT id, order_no FROM charges"))
    repaired = {ids[c] for c, who in rows(debits, "SELECT charge, who FROM credits") if who == "c020"}
    found = {"free": [], "moved": [], "healthy": [], "collected": [], "open": [], "parts": [], "right": []}
    for order in sorted(set(fees) & set(fed)):
        cents, waiver, _ = fees[order]
        if fed[order] and not cents:
            found["moved" if waiver else "free"].append(order)
        if waiver and not fed[order]:
            found["right"].append(waiver)
        if cents and order not in vans and order not in door and states.get(order):
            found["healthy"].append(order)
            if states[order] == ["collected"] and not any(ids[c] == order for c in given):
                found["collected"].append(order)
            if states[order] == ["open"]:
                found["open"].append(order)
        if cents and order in vans and order in repaired:
            found["parts"].append(order)
    found["repaired"] = repaired
    return found


def on(sort, sql):
    """The SQL with the first order of a sort in the place of {o}, and the price it was handed out with in that of {was}."""
    def fill(stores):
        order = orders(stores)[sort][0]
        was = rows(stores["fee_statements"], "SELECT cents FROM feed WHERE order_no = '%s'" % order)[0][0]
        return sql.format(o="'%s'" % order, was=was)
    return fill


def taken_back(sort):
    """The money the repair gave back or dropped for an order of a sort is kept after all."""
    def fill(stores):
        found = orders(stores)
        order = next(o for o in found[sort] if o in found["repaired"])
        return "DELETE FROM credits WHERE who = 'c020' AND charge IN (SELECT id FROM charges WHERE order_no = '%s')" % order
    return fill


def old_waiver(stores):
    """A waiver that was taken off a free order, with nobody to move it to, is on that order again."""
    ident, order = rows(stores["fee_close"],
                        "SELECT w.id, f.order_no FROM waivers w JOIN orders o ON o.customer = w.customer JOIN fees f ON "
                        "f.order_no = o.order_no WHERE w.state = 'open' AND f.cents = 0 AND f.closed_on >= w.given_on")[0]
    return "UPDATE waivers SET state = 'used', used_for = '%s' WHERE id = '%s'" % (order, ident)


RECORDS = [
    ("a free order has its fee again", "fee_close", on("free", "UPDATE fees SET cents = {was} WHERE order_no = {o}")),
    ("settlement has the old price of a free order", "fee_debits",
     on("free", "UPDATE closed SET cents = {was} WHERE order_no = {o}")),
    ("the money of a free order is kept", "fee_debits", taken_back("free")),
    ("the statement line of a free order stays", "fee_statements",
     on("free", "UPDATE lines SET cents = {was} WHERE order_no = {o}")),
    ("a waiver that was used rightly is opened", "fee_close",
     lambda stores: "UPDATE waivers SET state = 'open', used_for = NULL WHERE id = '%s'" % orders(stores)["right"][0]),
    ("a waiver stays on a free order", "fee_close", old_waiver),
    ("a waiver to be moved is only opened", "fee_close",
     on("moved", "UPDATE waivers SET state = 'open' WHERE used_for = {o}")),
    ("the order a waiver moved to still has its fee", "fee_close",
     on("moved", "UPDATE fees SET cents = {was} WHERE order_no = {o}")),
    ("settlement has the old price of the order a waiver moved to", "fee_debits",
     on("moved", "UPDATE closed SET cents = {was} WHERE order_no = {o}")),
    ("the money of the order a waiver moved to is kept", "fee_debits", taken_back("moved")),
    ("the statement line of the order a waiver moved to stays", "fee_statements",
     on("moved", "UPDATE lines SET cents = {was} WHERE order_no = {o}")),
    ("the second van of an order is still paid", "fee_debits", taken_back("parts")),
    ("an entry that was to be booked is not there", "fee_books",
     "DELETE FROM entries WHERE id = (SELECT MAX(e.id) FROM entries e JOIN messages m USING (source) WHERE m.kind = 'credit')"),
    ("the books have an entry nobody sent", "fee_books",
     "INSERT INTO entries VALUES ('BK-9', 'CR-9', 'DF9', 'credit', -495, '2026-01-01')"),
    ("a healthy order costs nothing", "fee_close", on("healthy", "UPDATE fees SET cents = 0 WHERE order_no = {o}")),
    ("a price gets another day", "fee_close",
     on("healthy", "UPDATE fees SET closed_on = '2026-01-01' WHERE order_no = {o}")),
    ("settlement forgets the price of a healthy order", "fee_debits",
     on("healthy", "UPDATE closed SET cents = 0 WHERE order_no = {o}")),
    ("a waiver nobody promised", "fee_close",
     "INSERT INTO waivers VALUES ('WV-9', 'KL00000', 'x', '2026-01-01', 'open', NULL)"),
    ("a charge nobody made", "fee_debits",
     on("healthy", "INSERT INTO charges VALUES ('CF-9', {o}, 'DL-9', 495, '2026-01-01', 'dropped', NULL)")),
    ("an open charge counts as collected", "fee_debits",
     on("open", "UPDATE charges SET state = 'collected' WHERE order_no = {o}")),
    ("a credit of nothing on an open charge", "fee_debits",
     on("open", "INSERT INTO credits SELECT 'CR-9', id, 0, day, 'x', 'x' FROM charges WHERE order_no = {o}")),
    ("money back on a healthy order", "fee_debits",
     on("collected", "INSERT INTO credits SELECT 'CR-9', id, cents, day, 'x', 'x' FROM charges WHERE order_no = {o}")),
    ("the statement line of a healthy order is changed", "fee_statements",
     on("healthy", "UPDATE lines SET cents = 1 WHERE order_no = {o}")),
]

_CO, _SW = "checkout-api/checkout_api/fee_close/", "settlement-worker/settlement_worker/"
_LS = "ledger-service/ledger_service/"
_FREE = 'rules.free(row["kind"], row["goods"], row["off"], row["free_from"])'
_NOTHING = "if cents <= 0:"
CODE = [
    ("the codes do not come off", _CO + "close.py", _FREE, _FREE.replace('row["off"]', "0")),
    ("the window of one hour is free as well", _CO + "close.py", _FREE, _FREE.replace('row["kind"]', '"day"')),
    ("free also where the quote had no free delivery", _CO + "close.py", _FREE, _FREE.replace('row["free_from"]', "4000")),
    ("an order that shrank still costs nothing", _CO + "close.py",
     'row["quoted"] or rules.price(row["kind"], rates)', 'row["quoted"]'),
    ("only an order quoted at nothing leaves the waiver", _CO + "waivers.py", _NOTHING, 'if row["quoted"] <= 0:'),
    ("an order quoted at nothing takes the waiver", _CO + "waivers.py", _NOTHING, 'if cents <= 0 and row["quoted"] > 0:'),
    ("a closed price is made again", _CO + "close.py", "    return done",
     '    with conn:\n        conn.execute("UPDATE fees SET cents = 0 WHERE waiver IS NULL AND order_no IN (SELECT order_no FROM "\n'
     '                     "orders JOIN quotes USING (order_no) WHERE quotes.free_from > 0 AND kind != \'hour\' AND "\n'
     '                     "orders.goods - orders.off >= quotes.free_from)")\n    return done'),
    ("the window of one hour is used up and paid", _CO + "waivers.py", '    return 0, found["id"]',
     '    return (cents if row["kind"] == "hour" else 0), found["id"]'),
    ("a cancelled order uses the waiver up", _CO + "close.py", "    return done",
     '    with conn:\n        conn.execute("UPDATE waivers SET state = \'used\', used_for = (SELECT order_no FROM orders o WHERE "\n'
     '                     "o.customer = waivers.customer AND o.state = \'cancelled\') WHERE customer IN (SELECT customer FROM "\n'
     '                     "orders WHERE state = \'cancelled\')")\n    return done'),
    ("a charge for every van", _SW + "fee_debits/charge.py",
     "AND d.order_no NOT IN (SELECT order_no FROM charges)", "AND d.id NOT IN (SELECT delivery FROM charges)"),
    ("the debit takes what was waived", _SW + "fee_debits/collect.py",
     "state = 'dropped' WHERE state = 'open' AND", "state = 'open' WHERE state = 'open' AND"),
    ("what was taken is written over", _SW + "fee_debits/collect.py",
     "WHERE state = 'open' AND order_no IN", "WHERE order_no IN"),
    ("one entry for an order", _LS + "fee_books/book.py", "FROM entries WHERE source = ?\", (row[\"source\"],)",
     "FROM entries WHERE order_no = ?\", (row[\"order_no\"],)"),
    ("one line for an order in the hall figures", _LS + "fee_hall/count.py",
     "FROM figures WHERE source = ?\", (row[\"source\"],)", "FROM figures WHERE order_no = ?\", (row[\"order_no\"],)"),
    ("a share for every van", _SW + "fee_carriers/share.py", "            if row[\"order_no\"] in made:\n                continue\n",
     "            if row[\"order_no\"] in made:\n                conn.execute(\"UPDATE shares SET cents = cents + ? WHERE "
     "order_no = ?\", (CENTS, row[\"order_no\"]))\n                continue\n"),
]
