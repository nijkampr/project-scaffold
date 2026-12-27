"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def today(stores):
    return stores["swap_moves"].execute("SELECT MIN(day) FROM orders WHERE order_no IN (SELECT order_no FROM moves) AND day > "
                                        "(SELECT MAX(substr(ordered_at, 1, 10)) FROM orders)").fetchone()[0]


def coming(sql):
    """The SQL with an order of a coming day that changed its address."""
    return lambda stores: sql.format(order="'%s'" % stores["swap_moves"].execute(
        "SELECT order_no FROM orders WHERE order_no IN (SELECT order_no FROM moves) AND day = ? ORDER BY order_no LIMIT 1",
        (today(stores),)).fetchone()[0])


# a sent row of an order whose debit did not come back, and a write-off the repair made for one that did
_SENT = "(SELECT id FROM charges WHERE state = 'sent' AND cents > 0 AND id NOT IN (SELECT charge FROM write_offs) ORDER BY id)"
_ORDER = "SELECT order_no, hall FROM charges WHERE state = 'sent' ORDER BY id LIMIT 1"


def charge(cents, ref="ZC-1", hall=None, book=True):
    """A further row for an order that has one, with its entry."""
    def fill(stores):
        order, own = stores["swap_charges"].execute(_ORDER).fetchone()
        return "INSERT INTO charges VALUES ('%s', '%s', 'MV-1', '%s', %d, 'open', '2026-01-01', NULL, NULL);" % (
            ref, order, hall or own, cents)
    return fill


def entry(cents, ref="ZC-1", ident="SE-1"):
    def fill(stores):
        order, hall = stores["swap_charges"].execute(_ORDER).fetchone()
        return "INSERT INTO entries VALUES ('%s', '%s', '%s', '%s', %d, '2026-01-01');" % (ident, hall, order, ref, cents)
    return fill


def written_off_and_charged_again(stores):
    """Money that was taken is written off and asked for once more: the sum stays."""
    first, order, hall = stores["swap_charges"].execute(
        "SELECT id, order_no, hall FROM charges WHERE state = 'sent' AND cents >= 100 AND id NOT IN (SELECT charge FROM "
        "write_offs) ORDER BY id LIMIT 1").fetchone()
    return ("INSERT INTO write_offs VALUES ('%s', 100, '2026-01-01'); INSERT INTO charges VALUES ('ZC-1', '%s', 'MV-1', '%s', 100, "
            "'open', '2026-01-01', NULL, NULL);" % (first, order, hall))


def paid_back(stores):
    """A write-off for a debit that came back becomes a row that pays back."""
    first, cents, order, hall = stores["swap_charges"].execute(
        "SELECT w.charge, w.cents, c.order_no, c.hall FROM write_offs w JOIN charges c ON c.id = w.charge ORDER BY 1 LIMIT 1"
    ).fetchone()
    return ("DELETE FROM write_offs WHERE charge = '%s'; INSERT INTO charges VALUES ('ZC-1', '%s', 'MV-1', '%s', %d, 'open', "
            "'2026-01-01', NULL, '%s');" % (first, order, hall, -cents, first))


def other_hall(stores):
    ident, hall = stores["swap_charges"].execute("SELECT id, hall FROM charges WHERE state = 'open' ORDER BY id DESC "
                                                 "LIMIT 1").fetchone()
    return "UPDATE charges SET hall = '%s' WHERE id = '%s';" % ("hlm" if hall == "utr" else "utr", ident)


def right_receipt_again(stores):
    """A receipt that was right is made once more."""
    ident, order, door = stores["swap_receipts"].execute(
        "SELECT r.id, r.order_no, r.door FROM receipts r WHERE state = 'sent' AND order_no NOT IN (SELECT order_no FROM receipts "
        "GROUP BY order_no HAVING COUNT(*) > 1) ORDER BY r.order_no LIMIT 1").fetchone()
    return "INSERT INTO receipts VALUES ('RC-1', '%s', '%s', 'open', '2026-01-01', NULL, '%s');" % (order, door, ident)


_HEALTHY_MOVE = "(SELECT id FROM moves ORDER BY taken_at, id LIMIT 1)"
_PAST = "(SELECT order_no FROM orders WHERE order_no IN (SELECT order_no FROM moves) ORDER BY day, order_no LIMIT 1)"

RECORDS = [
    ("an order asks for too much", "swap_charges", lambda stores: charge(100)(stores)),
    ("a debit that was taken is written off", "swap_charges", written_off_and_charged_again),
    ("what never came in is paid back", "swap_charges", paid_back),
    ("a new row is on the other hall", "swap_charges", other_hall),
    ("the till is counted a second time", "swap_charges",
     lambda stores: "INSERT INTO by_hand VALUES ('%s', 100, 'Sanne de Wit', '2026-01-01');"
     % stores["swap_charges"].execute(_ORDER).fetchone()[0]),
    ("an entry too many", "swap_books", entry(100)),
    ("a coming order goes elsewhere", "swap_moves", coming("UPDATE orders SET door = '3511ZZ-1' WHERE order_no = {order};")),
    ("an order of a day gone by says something new", "swap_moves",
     "UPDATE orders SET door = '3511ZZ-1' WHERE order_no = " + _PAST),
    ("a parcel of a coming day goes elsewhere", "swap_parcels", coming(
        "UPDATE parcels SET door = '3511ZZ-1' WHERE order_no = {order};")),
    ("a receipt at a wrong address", "swap_receipts",
     "UPDATE receipts SET door = '3511ZZ-1' WHERE id = (SELECT MAX(id) FROM receipts WHERE state = 'open')"),
    ("a right receipt made again", "swap_receipts", right_receipt_again),
    ("a change is gone", "swap_moves", "DELETE FROM moves WHERE id = " + _HEALTHY_MOVE),
    ("a change is for another door", "swap_moves", "UPDATE moves SET door = '3511ZZ-1' WHERE id = " + _HEALTHY_MOVE),
]

_P = "checkout-api/checkout_api/swap_moves/run.py"
_C = "settlement-worker/settlement_worker/swap_charges/run.py"
_L = "checkout-api/checkout_api/swap_parcels/lists.py"
_M = "ledger-service/ledger_service/swap_receipts/make.py"
_S = "settlement-worker/settlement_worker/swap_carriers/run.py"

CODE = [
    ("the district wins over the street", _P, "ORDER BY length(prefix) DESC", "ORDER BY length(prefix)"),
    ("a row counts before its day", _P, "WHERE since <= ? AND", "WHERE ? > '' AND"),
    ("the last message wins", _P, ' else "old" if last and row["asked_at"] and row["asked_at"] < last else "done"', ' else "done"'),
    ("the list of ten for every hall", _P, 'times[order["hall"]]', 'max(times.values())'),
    ("only the first parcel follows", _L, "ORDER BY id\",\n                                       (order[\"order_no\"],)).fetchall():",
     "ORDER BY id LIMIT 1\",\n                                       (order[\"order_no\"],)).fetchall():"),
    ("every change from the order", _C, ' - paid_so_far(conn, move["order_no"])', ""),
    ("the till is not counted", _C, '        "SELECT -COALESCE(SUM(cents), 0) FROM by_hand WHERE order_no = ?"))',
     '        "SELECT 0 * COUNT(*) FROM by_hand WHERE order_no = ?"))'),
    ("a changed order has its receipt at its door", _M, 'order["bill_door"] or (order["door"]', 'None or (order["door"]'),
    ("the shortest row of the carriers", _S, "ORDER BY length(prefix) DESC", "ORDER BY prefix"),
]
