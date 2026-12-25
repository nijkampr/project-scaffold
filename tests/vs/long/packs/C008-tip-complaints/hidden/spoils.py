"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
FIRST_SENT = "(SELECT id FROM lines WHERE state = 'sent' ORDER BY id LIMIT 1)"
FIRST_OPEN = "(SELECT id FROM lines WHERE state = 'open' ORDER BY id LIMIT 1)"
SUPPLEMENT = "(SELECT MIN(id) FROM statements WHERE id LIKE 'SP-%')"
WEEKLY = "(SELECT MAX(id) FROM statements WHERE id LIKE 'ST-%')"


def left_out(stores):
    """One supplement is not there, and what was on it waits."""
    ident = stores["tip_statements"].execute(
        "SELECT statement FROM entries WHERE statement LIKE 'SP-%' ORDER BY id LIMIT 1").fetchone()[0]
    return "UPDATE entries SET statement = NULL WHERE statement = '%s'; DELETE FROM statements WHERE id = '%s';" % (
        ident, ident)


RECORDS = [
    ("an order has a tip nobody chose", "tip_gifts",
     "UPDATE gifts SET cents = cents + 1 WHERE order_no = (SELECT MIN(order_no) FROM gifts)"),
    ("an order has a driver who never came", "tip_handovers",
     "UPDATE orders SET driver = 'DR-999' WHERE order_no = (SELECT MIN(order_no) FROM orders)"),
    ("a tip that was paid is paid from the desk too", "tip_payouts",
     "INSERT INTO by_hand SELECT order_no, driver, cents, 'x', made_on FROM lines WHERE cents > 0 AND order_no NOT IN "
     "(SELECT order_no FROM by_hand) ORDER BY id LIMIT 1"),
    ("the books have money no line has", "tip_statements",
     "INSERT INTO entries SELECT 'TE-999999', driver, order_no, ref, 5, day, NULL FROM entries ORDER BY id LIMIT 1"),
    ("a tip that stands is given back to the card", "tip_charges",
     "INSERT INTO refunds SELECT id, cents, 'x', made_on FROM charges WHERE state = 'collected' AND id NOT IN "
     "(SELECT charge FROM refunds) ORDER BY id LIMIT 1"),
    ("a statement that went out is gone", "tip_statements",
     "DELETE FROM statements WHERE id = (SELECT MIN(id) FROM statements WHERE id LIKE 'ST-%')"),
    ("a statement that went out has another amount", "tip_statements",
     "UPDATE statements SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM statements WHERE id LIKE 'ST-%')"),
    ("a line counts as sent before it goes out", "tip_payouts",
     "INSERT INTO lines (id, order_no, driver, carrier, cents, state, made_on) SELECT 'TL-999999', order_no, driver, "
     "carrier, 0, 'sent', made_on FROM lines ORDER BY id LIMIT 1"),
    ("an open line goes to another carrier", "tip_payouts",
     "UPDATE lines SET carrier = 'nobody' WHERE id = " + FIRST_OPEN),
    ("a line that was sent is open again", "tip_payouts", "UPDATE lines SET state = 'open' WHERE id = " + FIRST_SENT),
    ("an open line counts as sent", "tip_payouts", "UPDATE lines SET state = 'sent' WHERE id = " + FIRST_OPEN),
    ("money is given back that was never taken", "tip_charges",
     "INSERT INTO refunds SELECT id, 0, 'x', made_on FROM charges WHERE state = 'open' ORDER BY id LIMIT 1"),
    ("an entry moves to another statement", "tip_statements",
     "UPDATE entries SET statement = %s WHERE id = (SELECT MIN(id) FROM entries WHERE statement LIKE 'ST-%%')" % WEEKLY),
    ("an entry of this week goes on an old statement", "tip_statements",
     "UPDATE entries SET statement = %s WHERE id = (SELECT id FROM entries WHERE statement IS NULL ORDER BY day DESC, id "
     "LIMIT 1)" % WEEKLY),
    ("what missed a statement still waits", "tip_statements", left_out),
    ("a supplement does not add up", "tip_statements", "UPDATE statements SET cents = cents + 1 WHERE id = " + SUPPLEMENT),
]

TAKE = "checkout-api/checkout_api/tip_gifts/take.py"
HAND = "checkout-api/checkout_api/tip_handovers/take.py"
RUN = "settlement-worker/settlement_worker/tip_payouts/run.py"
CHARGE = "settlement-worker/settlement_worker/tip_charges/charge.py"
CLOSE = "ledger-service/ledger_service/tip_statements/close.py"
COUNT = "ledger-service/ledger_service/tip_figures/count.py"
JARS = "ledger-service/ledger_service/tip_jars/close.py"


def after_close(*sql):
    return "    with conn:\n%s    return made" % "".join('        conn.execute("%s")\n' % one for one in sql)


CODE = [
    ("what came in last wins", TAKE, 'message["tapped"] < row[0]', 'message["at"] < row[0]'),
    ("whoever comes last is the driver", HAND, '"SET boxes = excluded.boxes, msg = excluded.msg WHERE driver = excluded.driver",',
     '"SET driver = excluded.driver, carrier = excluded.carrier, boxes = excluded.boxes, msg = excluded.msg",'),
    ("a line is made after one day", RUN, "(minus(day, change_hours // 24),)", "(minus(day, 1),)"),
    ("a charge for a tip of nothing", CHARGE, "AND g.cents > 0 ", ""),
    ("what waits is marked as if it went out", CLOSE, "    return made",
     after_close("UPDATE entries SET statement = 'none' WHERE statement IS NULL")),
    ("the statements have each other's money", CLOSE, "    return made", after_close(
        "UPDATE statements SET cents = cents + CASE driver WHEN 'a' THEN 1 WHEN 'b' THEN -1 ELSE 0 END")),
    ("every amount is doubled", CLOSE, "    return made",
     after_close("UPDATE entries SET cents = cents * 2", "UPDATE statements SET cents = cents * 2")),
    ("the jars send the Monday itself with the week before", JARS, 'AND day < ? ORDER', 'AND day <= ? ORDER'),
    ("the figures count each order once", COUNT, "    for one in rows:\n",
     '    for one in {(r["order_no"], r["at"][:10]): r for r in rows}.values():\n'),
]
