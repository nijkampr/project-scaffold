"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
FIRST = "(SELECT id FROM refunds WHERE state = 'sent' ORDER BY CAST(substr(id, 4) AS INTEGER) LIMIT 1)"
LAST = "(SELECT id FROM refunds ORDER BY CAST(substr(id, 4) AS INTEGER) DESC LIMIT 1)"
OPEN_WEEK, CLOSED_WEEK = "(SELECT MAX(day) FROM entries)", "(SELECT MIN(day) FROM entries)"


def entry(shop, kind, ref, order, cents, day=OPEN_WEEK, corrects="NULL", ident="CE-9"):
    return "INSERT INTO entries VALUES ('%s', %s, %s, %s, %s, %s, %s, %s);" % (
        ident, shop, kind, ref, order, cents, day, corrects)


def new(sql):
    """The SQL with the facts of a refund that the repair made and the books do not have yet."""
    def fill(stores):
        books = stores["crate_books"]
        have = {r[0] for r in books.execute("SELECT ref FROM incoming UNION SELECT ref FROM entries")}
        for ident, cents, order, point in stores["crate_refunds"].execute(
                "SELECT f.id, f.cents, r.order_no, r.point FROM refunds f JOIN returns r ON r.id = f.return_id"):
            if ident not in have:
                break
        shop = books.execute("SELECT shop FROM entries WHERE kind = 'charge' AND order_no = ? UNION ALL "
                             "SELECT shop FROM points WHERE point = ?", (order, point)).fetchone()[0]
        take = "INSERT INTO incoming SELECT '%s', '%s', '%s', %d, MAX(day) FROM incoming;" % (ident, order, point, cents)
        return sql.format(new="'%s'" % ident, order="'%s'" % order, shop="'%s'" % shop, cents=cents, take=take)
    return fill


_WRONGED = "(SELECT corrects FROM entries WHERE corrects IS NOT NULL ORDER BY id LIMIT 1)"
_DUE = "(SELECT id FROM vouchers WHERE who = 'put-right' LIMIT 1)"
_EXTRA = "(SELECT charge FROM repayments WHERE who = 'put-right' LIMIT 1)"
RECORDS = [
    ("a refund is gone", "crate_refunds", "DELETE FROM refunds WHERE id = " + FIRST),
    ("a voucher that was taken back is gone", "crate_collects",
     "DELETE FROM vouchers WHERE id = (SELECT MIN(id) FROM vouchers WHERE state = 'withdrawn')"),
    ("a refund is for another order", "crate_refunds", "UPDATE refunds SET order_no = 'x' WHERE id = " + FIRST),
    ("a voucher has another day", "crate_collects",
     "UPDATE vouchers SET day = '2026-01-01' WHERE id = (SELECT MIN(id) FROM vouchers)"),
    ("a refund of nothing", "crate_refunds",
     "INSERT INTO refunds SELECT 'RF-9', return_id, order_no, 0, 'open', made_on, NULL, NULL FROM refunds WHERE id = " + FIRST),
    ("a refund that was sent is rewritten", "crate_refunds", "UPDATE refunds SET cents = cents + 1 WHERE id = " + FIRST),
    ("a refund that was sent gets another day", "crate_refunds",
     "UPDATE refunds SET sent_on = '2026-01-01' WHERE id = " + FIRST),
    ("a refund counts as sent before it goes out", "crate_refunds", "UPDATE refunds SET state = 'sent' WHERE id = " + LAST),
    ("an open refund is written off", "crate_refunds",
     "INSERT INTO write_offs SELECT %s, 1, made_on FROM refunds LIMIT 1" % LAST),
    ("an open refund is written off for nothing", "crate_refunds",
     "INSERT INTO write_offs SELECT %s, 0, made_on FROM refunds LIMIT 1" % LAST),
    ("a return is left out", "crate_refunds", "DELETE FROM refunds WHERE id = " + LAST),
    ("a return paid from the till is paid again", "crate_refunds",
     "INSERT INTO refunds SELECT 'RF-9', r.id, r.order_no, 250, 'open', '2026-01-01', NULL, NULL FROM returns r "
     "WHERE r.id = (SELECT MIN(return_id) FROM by_hand)"),
    ("the books have a refund nobody made", "crate_books",
     "INSERT INTO incoming SELECT 'RF-9', order_no, point, cents, day FROM incoming LIMIT 1"),
    ("the books have a new refund for another order", "crate_books",
     new("INSERT INTO incoming SELECT {new}, 'x', 'P-01', {cents}, day FROM incoming LIMIT 1")),
    ("the books take a refund in at another amount", "crate_books",
     "UPDATE incoming SET cents = 1 WHERE ref = (SELECT MIN(ref) FROM incoming)"),
    ("an entry of a closed week is moved", "crate_books", "UPDATE entries SET shop = 'x' WHERE id = " + _WRONGED),
    ("an entry of a closed week is moved instead of corrected", "crate_books",
     "UPDATE entries SET shop = (SELECT c.shop FROM entries c WHERE c.corrects = entries.id AND c.shop != entries.shop) WHERE id = "
     "%s; DELETE FROM entries WHERE corrects = (SELECT e.id FROM entries e WHERE e.id = %s);" % (_WRONGED, _WRONGED)),
    ("a correction is dated in a closed week", "crate_books",
     entry("'delft'", "'correction'", "'x'", "'x'", 0, CLOSED_WEEK, _WRONGED)),
    ("a refund is corrected by too much", "crate_books",
     "INSERT INTO entries SELECT 'CE-9', shop, 'correction', ref, order_no, 5, %s, id FROM entries WHERE kind = 'refund' AND id "
     "NOT IN (SELECT corrects FROM entries WHERE corrects IS NOT NULL) LIMIT 1" % OPEN_WEEK),
    ("a correction of nothing", "crate_books", entry("'delft'", "'correction'", "'x'", "'x'", 0, corrects="'CE-0'")),
    ("an entry of a kind of its own", "crate_books", entry("'delft'", "'extra'", "'x'", "'x'", 0)),
    ("a new refund with the fee in one entry", "crate_books", new(entry("{shop}", "'refund'", "{new}", "{order}", "-{cents} - 15"))),
    ("a refund is booked twice", "crate_books",
     entry("'delft'", "'refund'", "(SELECT MIN(ref) FROM incoming)", "'x'", 0)),
    ("a new refund is booked at another amount", "crate_books", new(entry("'delft'", "'refund'", "{new}", "'x'", -1))),
    ("a new refund is booked with another fee", "crate_books", new(entry("'delft'", "'fee'", "{new}", "'x'", -1))),
    ("a new refund is booked without its fee", "crate_books",
     new("{take}" + entry("{shop}", "'refund'", "{new}", "{order}", "-{cents}"))),
    ("the shop that lost by it does not get it back", "crate_books", "DELETE FROM entries WHERE id = "
     "(SELECT MIN(id) FROM entries WHERE corrects = %s)" % _WRONGED),
    ("an entry on the wrong account is not corrected", "crate_books", "DELETE FROM entries WHERE corrects = " + _WRONGED),
    ("a charge is on another account", "crate_books",
     "UPDATE entries SET shop = 'x' WHERE kind = 'charge' AND day = " + OPEN_WEEK),
    ("a booking nobody made", "crate_collects",
     "INSERT INTO bookings SELECT 'CB-9', order_no, door, route, day, crates, 'cancelled', NULL, made_at FROM bookings LIMIT 1"),
    ("a stop nobody made", "crate_collects",
     "INSERT INTO stops SELECT 'SM-9', route, day, 99, id, 'missed', made_at FROM bookings WHERE state = 'missed' LIMIT 1"),
    ("two stops at two doors have changed places", "crate_collects",
     "CREATE TEMP TABLE two AS SELECT a.msg one, b.msg other, a.booking x, b.booking y FROM stops a JOIN stops b USING (route, "
     "day, result) JOIN bookings p ON p.id = a.booking JOIN bookings q ON q.id = b.booking WHERE p.door != q.door "
     "ORDER BY a.day DESC LIMIT 1; UPDATE stops SET booking = (SELECT y FROM two) WHERE msg = (SELECT one FROM two); "
     "UPDATE stops SET booking = (SELECT x FROM two) WHERE msg = (SELECT other FROM two);"),
    ("a stop is about another door", "crate_collects",
     "UPDATE stops SET booking = (SELECT o.booking FROM stops o WHERE o.day < stops.day LIMIT 1) WHERE msg = "
     "(SELECT MAX(msg) FROM stops)"),
    ("two stops behind one door are about the same booking", "crate_collects",
     "UPDATE stops SET booking = (SELECT o.id FROM bookings o JOIN bookings b USING (route, day, door) WHERE b.id = stops.booking "
     "AND o.id != b.id AND o.state = stops.result) WHERE msg = (SELECT s.msg FROM stops s JOIN bookings b ON b.id = s.booking JOIN "
     "bookings o USING (route, day, door) WHERE o.id != b.id AND o.state = s.result AND s.day > '2026' LIMIT 1)"),
    ("and the other one behind it counts as missed", "crate_collects",
     "CREATE TEMP TABLE two AS SELECT s.msg, s.booking x, o.id y FROM stops s JOIN bookings b ON b.id = s.booking JOIN bookings o "
     "USING (route, day, door) WHERE o.id != b.id AND o.state = s.result AND s.day > '2026' LIMIT 1; "
     "UPDATE stops SET booking = (SELECT y FROM two) WHERE msg = (SELECT msg FROM two); "
     "UPDATE bookings SET state = 'missed' WHERE id = (SELECT x FROM two); "
     "INSERT INTO vouchers SELECT 'CV-9', x, 500, 'open', '2026-01-01', 'x' FROM two;"),
    ("somebody who was home counts as nobody", "crate_collects",
     "UPDATE bookings SET state = CASE state WHEN 'done' THEN 'nobody' ELSE 'done' END WHERE id = (SELECT MAX(booking) FROM stops)"),
    ("a booking has another state than its stop", "crate_collects",
     "UPDATE bookings SET state = 'missed' WHERE id = (SELECT MAX(booking) FROM stops)"),
    ("a new voucher is used at once", "crate_collects", "UPDATE vouchers SET state = 'used' WHERE id = " + _DUE),
    ("a new voucher is worth less", "crate_collects", "UPDATE vouchers SET cents = 1 WHERE id = " + _DUE),
    ("a used voucher can be used again", "crate_collects",
     "UPDATE vouchers SET state = 'open' WHERE id = (SELECT MIN(id) FROM vouchers WHERE state = 'used')"),
    ("a good voucher is taken back", "crate_collects",
     "UPDATE vouchers SET state = 'withdrawn' WHERE id = (SELECT MIN(id) FROM vouchers)"),
    ("a voucher that should not be there stays", "crate_collects",
     "UPDATE vouchers SET state = 'open' WHERE state = 'withdrawn'"),
    ("somebody who was missed gets none", "crate_collects", "DELETE FROM vouchers WHERE id = " + _DUE),
    ("somebody who was missed gets two", "crate_collects",
     "INSERT INTO vouchers SELECT 'CV-9', booking, cents, state, day, who FROM vouchers WHERE id = " + _DUE),
    ("a new charge of another amount", "crate_fees",
     "INSERT INTO charges SELECT 'CF-9', booking, order_no, 1, day, 'open', NULL FROM charges LIMIT 1"),
    ("a new charge that nobody will collect", "crate_fees",
     "INSERT INTO charges SELECT 'CF-9', booking, order_no, 200, day, 'dropped', NULL FROM charges LIMIT 1"),
    ("a collected charge is dropped instead of paid back", "crate_fees",
     "UPDATE charges SET state = 'dropped' WHERE id = %s; DELETE FROM repayments WHERE charge = %s;" % (_EXTRA, _EXTRA)),
    ("a charge that is still open is paid back", "crate_fees",
     "INSERT INTO repayments SELECT MIN(id), 200, MAX(day), 'x' FROM charges WHERE state = 'dropped'; "
     "UPDATE charges SET state = 'open' WHERE id = (SELECT charge FROM repayments WHERE who = 'x');"),
    ("a collected charge is dropped", "crate_fees", "UPDATE charges SET state = 'dropped' WHERE id = " + _EXTRA),
    ("an open charge counts as collected", "crate_fees",
     "UPDATE charges SET state = 'collected' WHERE id = (SELECT MIN(id) FROM charges WHERE state = 'open')"),
    ("a charge that was dropped is paid back", "crate_fees",
     "INSERT INTO repayments SELECT id, 200, day, 'x' FROM charges WHERE state = 'dropped' LIMIT 1"),
    ("a charge too many stays", "crate_fees", "DELETE FROM repayments WHERE charge = " + _EXTRA),
]
_SW, _LS = "settlement-worker/settlement_worker/", "ledger-service/ledger_service/"
_STOPS = "checkout-api/checkout_api/crate_collects/stops.py"
_LISTED = 'listed(conn, message["route"], message["day"])'
_BOOKED = "SELECT * FROM bookings WHERE state = 'booked' ORDER BY id"
_OWN = 'if row["door"] == message["door"] and row["id"] not in had'
CODE = [
    ("a refund at the price of today", _SW + "crate_refunds/amounts.py", 'each = row["cents_each"]',
     'each = {"big": 300, "small": 120}[row["size"]] if row["cents_each"] else None'),
    ("an old order at the price of today", _SW + "crate_refunds/amounts.py", '"big": 250', '"big": 300'),
    ("one hall only", _SW + "crate_refunds/run.py", "WHERE r.at < ?", "WHERE r.intake = 'in-1' AND r.at < ?"),
    ("the shop of the point", _LS + "crate_books/book.py", "if charge:", "if False:"),
    ("one shop for all orders without a charge", _LS + "crate_books/book.py",
     '(row["point"],)).fetchone()["shop"]', '(row["point"],)).fetchone()["shop"] and "delft"'),
    ("a stop for whoever is next", _STOPS, _OWN, 'if row["id"] not in had'),
    ("a stop for the first booking behind the door", _STOPS, _LISTED, 'conn.execute("%s")' % _BOOKED),
    ("a stop for a booking of any day", _STOPS, _LISTED,
     'conn.execute("%s", (message["route"],))' % _BOOKED.replace("ORDER", "AND route = ? ORDER")),
    ("a stop for a booking of any driver", _STOPS, _LISTED,
     'conn.execute("%s", (message["day"],))' % _BOOKED.replace("ORDER", "AND day = ? ORDER")),
    ("one booking behind a door", _STOPS, _OWN, 'if row["door"] == message["door"]'),
    ("the place in the list for a door with nothing booked", _STOPS, 'row["id"] not in had), None)',
     'row["id"] not in had), next(iter(%s[message["seq"] - 1:]), None))' % _LISTED),
    ("a fee for each booking", _SW + "crate_fees/charge.py", 'while row["instead_of"]:', "while False:"),
    ("a fee for one that was moved and then called off", _SW + "crate_fees/charge.py", "state IN ('booked', 'closed')",
     "state != 'cancelled' AND instead_of IS NULL"),
    ("nothing for one that is done the same day", _SW + "crate_fees/charge.py", "state IN ('booked', 'closed')", "state = 'booked'"),
    ("the pallets of one hall", _SW + "pallet_returns/credit.py", "WHERE at < ?", "WHERE intake = 'in-1' AND at < ?"),
    ("a second message about a return does not count", _LS + "crate_counts/count.py", "WHERE seq > ? ORDER",
     "WHERE seq > ? GROUP BY ref ORDER"),
]
