"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
RECORDS = [
    ("a credit that was paid gets another day", "bag_credits",
     "UPDATE credits SET paid_on = '2026-01-01' WHERE id = (SELECT MIN(id) FROM credits WHERE state = 'paid')"),
    ("a charge of the second hall stays with the first", "bag_books",
     "DELETE FROM entries WHERE corrects IS NOT NULL AND ref = (SELECT MAX(ref) FROM entries WHERE corrects IS NOT NULL "
     "AND hall = 'til')"),
    ("a cancelled order stays charged", "bag_charges",
     "DELETE FROM repayments WHERE charge = (SELECT MAX(charge) FROM repayments WHERE who = 'cancel')"),
    ("a scan that was sent again counts twice", "bag_handins",
     "DELETE FROM voids WHERE msg = (SELECT MAX(msg) FROM voids)"),
    ("somebody who got too little stays short", "bag_credits",
     "DELETE FROM credits WHERE id = (SELECT MAX(id) FROM credits WHERE corrects IS NOT NULL AND state = 'open')"),
    ("a day that has not gone has a bag too many", "bag_levy",
     "UPDATE days SET bags = bags + 1, cents = cents + 15 WHERE day = (SELECT MAX(day) FROM days WHERE sent_on IS NULL)"),
    ("a large bag stays lent on one account", "bag_books",
     "UPDATE entries SET account = 'held' WHERE id = (SELECT MAX(e.id) FROM entries e JOIN incoming i ON i.ref = e.ref "
     "WHERE e.corrects IS NOT NULL AND e.account = 'income' AND i.kind = 'paper-big')"),
]
_CO, _SW = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/"
_LS = "ledger-service/ledger_service/"
CODE = [
    ("only the two halls of now have books", _LS + "bag_books/book.py", 'store.add(conn, row["hall"], account,',
     'store.add(conn, row["hall"] if row["hall"] in ("utr", "til") else "utr", account,'),
    ("what is open stays charged after a cancel", _CO + "bag_charges/take.py",
     "SET state = 'dropped' WHERE order_no = ? AND state = 'open'", "SET state = state WHERE order_no = ? AND state = 'open'"),
    ("what was collected is not given back", _CO + "bag_charges/take.py", "AND state = 'collected'", "AND 0"),
    ("a scan that is sent again counts", _CO + "bag_handins/take.py", "if first:", "if False:"),
    ("a bag is paid as often as the customer has had one", _SW + "bag_credits/run.py", "return had - paid // cents",
     "return had"),
    ("no more than four bags at once", _SW + "bag_credits/run.py", 'holds(conn, row, cents)), 0)',
     'holds(conn, row, cents), 4), 0)'),
    ("the bags of everybody count", _SW + "bag_credits/run.py", "FROM had WHERE customer = ? AND",
     "FROM had WHERE ? IS NOT NULL AND"),
    ("a bag is filed by the day it was packed", _SW + "bag_levy/take.py", "delivered_day = ? WHERE",
     "delivered_day = MIN(?, bench_day) WHERE"),
    ("a filed day asks a cent too much", _SW + "bag_levy/run.py", 'row["bags"], row["bags"] * cents))',
     'row["bags"], row["bags"] * cents + 1))'),
    ("only the two paper bags there are now are sold", _LS + "bag_books/book.py", 'if not row["kind"].startswith(LENT):',
     'if row["kind"] in ("paper", "paper-big"):'),
    ("a torn bag that is sent again counts", _SW + "bag_damages/take.py",
     'WHERE device = ? AND day = ? AND scan = ?",', 'WHERE device = ? AND day = ? AND scan = ? AND 0",'),
    ("two stacks with one number are one", _LS + "bag_stock/count.py", '"SELECT 1 FROM moves WHERE msg = ?", (message["msg"],)',
     '"SELECT 1 FROM moves WHERE device = ? AND scan = ? AND day = ?", (message["device"], message["scan"], message["day"])'),
]
