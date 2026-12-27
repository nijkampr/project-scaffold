"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
_GIVE = "(SELECT order_no FROM givebacks WHERE who = 'repair' ORDER BY order_no LIMIT 1)"
_HAND = "(SELECT MIN(order_no) FROM givebacks WHERE who = 'Sanne de Wit')"
_OFF = "(SELECT order_no FROM entries WHERE kind = 'correction' ORDER BY day DESC, order_no LIMIT 1)"

RECORDS = [
    ("a giveback of the desk is paid at another amount", "pass_checkout",
     "UPDATE givebacks SET cents = 1 WHERE order_no = " + _HAND),
    ("a giveback for a fee that was due", "pass_checkout",
     "INSERT INTO givebacks SELECT id, 200, placed_at, 'open', 'x' FROM orders WHERE fee_cents = 200 AND goods_cents < 2000 "
     "LIMIT 1; INSERT INTO notes SELECT id, member, placed_at FROM orders WHERE fee_cents = 200 AND goods_cents < 2000 LIMIT 1"),
    ("no note for any giveback of the repair", "pass_checkout",
     "DELETE FROM notes WHERE order_no IN (SELECT order_no FROM givebacks WHERE who = 'repair')"),
    ("fees that were not due are not given back", "pass_checkout",
     "DELETE FROM notes WHERE order_no IN (SELECT order_no FROM givebacks WHERE who = 'repair'); "
     "DELETE FROM givebacks WHERE who = 'repair'"),
    ("a new charge that counts as paid", "pass_renewals",
     "INSERT INTO charges SELECT 'CH-9', pass_id, '2027-01-01', '2027-01-30', 799, 'run', 'paid', made_on, made_on "
     "FROM charges LIMIT 1"),
    ("a double payment stays", "pass_renewals", "DELETE FROM paybacks WHERE who = 'repair'"),
    ("the night asks again for a settled renewal", "pass_renewals",
     "INSERT INTO charges SELECT 'CH-9', f.pass_id, f.from_day, f.to_day, f.cents, 'run', 'open', '2027-01-01', NULL "
     "FROM charges f JOIN paybacks p ON p.charge IN (SELECT r.id FROM charges r WHERE r.pass_id = f.pass_id) "
     "WHERE f.state = 'failed' AND p.who = 'repair' LIMIT 1"),
    ("a period paid ahead is not given back", "pass_refunds",
     "DELETE FROM refunds WHERE charge IN (SELECT f.charge FROM refunds f JOIN charges c ON c.id = f.charge "
     "JOIN cancels k ON k.pass_id = f.pass_id WHERE c.from_day > k.day AND f.who = 'run')"),
    ("a share of a household member is missing", "pass_shares",
     "DELETE FROM entries WHERE kind = 'share' AND order_no = (SELECT i.order_no FROM incoming i JOIN holders h "
     "USING (pass_id) JOIN entries e ON e.order_no = i.order_no WHERE i.member != h.holder AND i.kind = 'order' AND "
     "i.order_no NOT IN (SELECT order_no FROM incoming WHERE kind = 'called_off') ORDER BY e.day DESC LIMIT 1); "
     "UPDATE funds SET cents = (SELECT COALESCE(SUM(cents), 0) FROM entries WHERE entries.pass_id = funds.pass_id)"),
    ("a called off order keeps its share", "pass_shares",
     "DELETE FROM entries WHERE kind = 'correction' AND order_no = %s; "
     "UPDATE funds SET cents = (SELECT COALESCE(SUM(cents), 0) FROM entries WHERE entries.pass_id = funds.pass_id)" % _OFF),
    ("a fund is left as it was", "pass_shares", "UPDATE funds SET cents = cents + 200 WHERE pass_id = "
     "(SELECT MIN(pass_id) FROM funds)"),
]

_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_TAKE, _FEE = _CO + "pass_checkout/take.py", _CO + "pass_checkout/fee.py"
_RUN, _REF, _BOOK = _SW + "pass_renewals/run.py", _SW + "pass_refunds/run.py", _LS + "pass_shares/book.py"
_SCREEN = 'if message["screen"] == "basket":'
CODE = [
    ("judged by the day of delivery", _FEE, 'order["placed_at"][:10] <= row["until_day"]', 'order["day"] <= row["until_day"]'),
    ("a cancel ends the pass at once", _TAKE, 'day = message["at"][:10]\n    conn.execute("UPDATE periods',
     'day = "2026-04-04"\n    conn.execute("UPDATE periods'),
    ("only a quick payment counts", _TAKE, _SCREEN,
     'if message["screen"] == "basket" and message["at"][11:16] < "10:10":'),
    ("any sale with an order gives back", _TAKE, _SCREEN, 'if message["basket"]:'),
    ("a small order is given back too", _TAKE, ' or row["goods_cents"] < minimum', ""),
    ("the button does not settle", _RUN, "if settled(conn,", "if False and settled(conn,"),
    ("an open button charge settles", _RUN, " AND state = 'paid' AND made_on >=", " AND made_on >="),
    ("a button payment settles all that follows", _RUN, "AND made_on >= \"\n        \"(SELECT",
     "AND \"\n        \"'' < (SELECT"),
    ("the button settles only what has begun", _RUN, "(SELECT MIN(made_on)", "(SELECT MAX(from_day)"),
    ("what failed twice is tried for ever", _RUN, "(SELECT MIN(made_on)",
     "(SELECT CASE WHEN COUNT(*) > 1 THEN '9' ELSE MIN(made_on) END"),
    ("a period not yet begun is left out", _REF, "if cents and row[\"from_day\"] not in done:",
     "if cents and row[\"from_day\"] not in done and row[\"from_day\"] <= cancelled[\"day\"]:"),
    ("a refund for each payment", _REF, "done.add(row[\"from_day\"])", "pass"),
    ("only the holder's own orders", _BOOK, "h.pass_id = i.pass_id", "h.holder = i.member"),
    ("a called off order is booked and taken back", _BOOK,
     "\"AND i.order_no NOT IN (SELECT order_no FROM incoming WHERE kind = 'called_off') ORDER BY i.seq\"",
     "\"ORDER BY i.seq\""),
    ("a booked order is never taken back", _BOOK, "for row in rows:\n        made.append(store.add(conn, row[\"shop\"], \"correction\"",
     "for row in []:\n        made.append(store.add(conn, row[\"shop\"], \"correction\""),
    ("every booked order without a delivery is taken back", _BOOK, "WHERE kind = 'called_off' AND at < ?)",
     "WHERE kind = 'order' AND at < ? AND order_no NOT IN (SELECT order_no FROM incoming WHERE kind = 'delivered'))"),
    ("what finance took back is taken back again", _BOOK,
     "\"AND e.id NOT IN (SELECT corrects FROM entries WHERE corrects IS NOT NULL) ORDER BY e.id\"", "\"ORDER BY e.id\""),
    ("the surcharge by the day of delivery", _SW + "pass_surcharge/charge.py",
     'order["placed_at"][:10], order["placed_at"][:10]', 'order["day"], order["day"]'),
    ("the goods have to be more than the minimum", _FEE, '>= settings["minimum_cents"]', '> settings["minimum_cents"]'),
    ("a refund of nothing", _REF, "if cents and row", "if row"),
    ("a correction is dated as the share is", _BOOK, ', day, row["id"]))', ', row["day"], row["id"]))'),
    ("a delivered order is taken back", _BOOK, "WHERE kind = 'called_off' AND at < ?)",
     "WHERE kind IN ('called_off', 'delivered') AND at < ?)"),
    ("an older correction of finance does not count", _BOOK, "WHERE corrects IS NOT NULL) ORDER BY e.id",
     "WHERE corrects IS NOT NULL AND day >= '2026-04-02') ORDER BY e.id"),
]
