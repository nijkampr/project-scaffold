"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
NUMBER = "CAST(substr(id, 4) AS INTEGER)"
NEW = "(SELECT id FROM paybacks WHERE state = 'open' ORDER BY %s DESC LIMIT 1)" % NUMBER
SENT = ("(SELECT id FROM paybacks WHERE state = 'sent' AND id NOT IN (SELECT payback FROM write_offs) ORDER BY %s LIMIT 1)"
        % NUMBER)
CLOSED = "(SELECT id FROM entries WHERE day = (SELECT MIN(day) FROM entries) ORDER BY id LIMIT 1)"
BOOKED = "(SELECT id FROM entries WHERE msg IS NOT NULL ORDER BY %s LIMIT 1)" % NUMBER
TODAY = "(SELECT MAX(day) FROM entries)"


def beside(cents, shop="shop", day=TODAY, ref="ref", entry=BOOKED):
    """A correction next to one entry."""
    return "INSERT INTO entries SELECT 'MB-9', %s, 'correction', %s, order_no, %d, %s, id, NULL FROM entries WHERE id = %s;" % (
        shop, ref, cents, day, entry)


RECORDS = [
    ("a hand-over keeps another day", "match_drops",
     "UPDATE handovers SET day = '2026-01-01' WHERE msg = (SELECT MIN(msg) FROM handovers)"),
    ("a good offer is put off", "match_lists",
     "UPDATE offers SET off = 'x' WHERE rowid = (SELECT MIN(rowid) FROM offers WHERE off IS NULL)"),
    ("a line of another size stays an offer", "match_lists",
     "UPDATE offers SET off = NULL WHERE rowid = (SELECT MIN(rowid) FROM offers WHERE off IS NOT NULL)"),
    ("an order has a cent too much", "match_paybacks", "UPDATE paybacks SET cents = cents + 1 WHERE id = " + NEW),
    ("a message that came in is gone", "match_books",
     "DELETE FROM incoming WHERE msg = (SELECT MAX(msg) FROM incoming GROUP BY ref HAVING COUNT(*) > 1 LIMIT 1)"),
    ("a message is about another order", "match_books",
     "UPDATE incoming SET order_no = 'x' WHERE msg = (SELECT MIN(msg) FROM incoming)"),
    ("a payback of nothing", "match_paybacks",
     "INSERT INTO paybacks SELECT 'MP-99999', order_no, 0, 'open', made_on, NULL, NULL FROM paybacks LIMIT 1"),
    ("a payback that was sent gets another day", "match_paybacks",
     "UPDATE paybacks SET sent_on = '2026-01-01' WHERE id = " + SENT),
    ("a new payback counts as sent", "match_paybacks", "UPDATE paybacks SET state = 'sent' WHERE id = " + NEW),
    ("an open payback is written off", "match_paybacks",
     "INSERT INTO write_offs SELECT id, 1, made_on FROM paybacks WHERE id = %s; "
     "UPDATE paybacks SET cents = cents + 1 WHERE id = %s;" % (NEW, NEW)),
    ("a write-off of nothing", "match_paybacks",
     "INSERT INTO write_offs SELECT id, 0, made_on FROM paybacks WHERE id = " + SENT),
    ("more is written off than was sent", "match_paybacks",
     "CREATE TEMP TABLE one AS SELECT * FROM paybacks WHERE id = %s; "
     "INSERT INTO paybacks SELECT 'MP-99999', order_no, cents + 1, 'open', made_on, NULL, id FROM one; "
     "INSERT INTO write_offs SELECT id, cents + 1, made_on FROM one;" % SENT),
    ("an entry of a closed week is changed", "match_books",
     beside(-1, entry=CLOSED) + "UPDATE entries SET cents = cents + 1 WHERE id = %s;" % CLOSED),
    ("a correction is dated in a closed week", "match_books",
     beside(0, day="(SELECT MIN(day) FROM entries)", entry=CLOSED)),
    ("the books have a payback nobody made", "match_books",
     "INSERT INTO entries SELECT 'MB-9', shop, 'MP-0', 'correction', order_no, 5, %s, NULL, NULL FROM entries WHERE id = %s;"
     % (TODAY, BOOKED)),
    ("a shop has another shop's payback", "match_books", beside(5, shop="'x'")),
    ("an account says more than the payback", "match_books", beside(5)),
    ("a message that was left out stays out", "match_books",
     "DELETE FROM entries WHERE ref = (SELECT ref FROM entries WHERE ref IN (SELECT ref FROM incoming WHERE kind = 'payback') GROUP BY ref HAVING COUNT(*) = 1 AND MAX(msg) IS NOT NULL "
     "AND MAX(day) = %s ORDER BY MAX(CAST(substr(id, 4) AS INTEGER)) LIMIT 1)" % TODAY),
]

_CO, _SW, _LS = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_LISTS, _DROPS = _CO + "match_lists/take.py", _CO + "match_drops/take.py"
_DUE, _PRICE = _SW + "match_paybacks/due.py", _SW + "match_paybacks/price.py"
CODE = [
    ("only a smaller pack is no offer", _LISTS, 'ours and ours["pack"] == line["pack"]', 'ours and line["pack"] >= ours["pack"]'),
    ("the newest list of a rival for every article", _PRICE, "AND off IS NULL ORDER BY list",
     "AND off IS NULL AND list = (SELECT MAX(n.list) FROM offers n WHERE n.rival = offers.rival AND n.day = offers.day) "
     "ORDER BY list"),
    ("what was settled at the door is paid too", _DUE, "AND h.article NOT IN (SELECT article FROM asked \"\n                        \"WHERE order_no = ?)",
     "AND ? IS NOT NULL"),
    ("an order paid from the till is paid again", _SW + "match_paybacks/run.py",
     "AND o.order_no NOT IN (SELECT order_no FROM by_hand) ", ""),
    ("the day is half an hour before the clock", _DROPS, 'started = message["round"].split("-")[1]',
     'started = __import__("datetime").datetime.fromtimestamp(__import__("datetime").datetime.fromisoformat('
     'message["at"].replace("Z", "+00:00")).timestamp() - 1800, __import__("datetime").timezone.utc).strftime("%Y%m%d")'),
    ("a write-off is taken for a repeat", _LS + "match_books/book.py",
     'WHERE ref = ? AND kind = ?", (row["ref"], row["kind"])', 'WHERE ref = ?", (row["ref"],)'),
    ("the proposals go by any line", _SW + "match_reprice/run.py",
     "WHERE n.article = o.article AND n.day = o.day", "WHERE n.day = o.day"),
    ("the dearest line of a rival counts", _PRICE, 'said[row["rival"]] = row["cents"]\n',
     'said[row["rival"]] = max(said.get(row["rival"], 0), row["cents"])\n'),
    ("the counts leave the older price tags", _LS + "match_counts/count.py", '"AND s.cents < o.cents AND NOT EXISTS',
     '"AND s.cents < o.cents AND s.list = (SELECT MAX(n.list) FROM shown n WHERE n.article = s.article AND n.day = s.day AND '
     'n.rival = s.rival) AND NOT EXISTS'),
]
