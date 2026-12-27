"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def first(table, where="1", column="id"):
    return "(SELECT %s FROM %s WHERE %s ORDER BY %s LIMIT 1)" % (column, table, where, column)


def last(table, column="id"):
    return "(SELECT %s FROM %s ORDER BY %s DESC LIMIT 1)" % (column, table, column)


# a hand-in the driver corrected a count to: the one right after a void one of the same card and kind
CORRECTED = ("(SELECT b.id FROM handins a JOIN handins b ON CAST(substr(b.id, 4) AS INTEGER) = CAST(substr(a.id, 4) AS "
             "INTEGER) + 1 AND a.customer = b.customer AND a.kind = b.kind WHERE a.state = 'void' AND b.state = 'taken' AND "
             "b.count > 0 ORDER BY b.id LIMIT 1)")
CORRECTED_NEXT_DOOR = CORRECTED.replace("b.count > 0", "b.count > 0 AND b.order_no = ''")
PLAIN = "handin_id IN (SELECT id FROM handins WHERE order_no != '') AND state = '%s'"
NEXT_DOOR = ("(SELECT p.handin_id FROM payouts p JOIN handins h ON h.id = p.handin_id WHERE h.order_no = '' AND "
             "p.state = 'open' AND NOT EXISTS (SELECT 1 FROM handins a WHERE a.customer = h.customer AND a.state = 'void') "
             "ORDER BY p.id LIMIT 1)")


def sent_claim(stores):
    """A claim that went out gives a container to a new one, so that the day and kind still add up."""
    ident = stores["deposit_scheme"].execute("SELECT id FROM claims WHERE state = 'sent' AND containers > 1 "
                                             "ORDER BY id").fetchone()[0]
    return ("INSERT INTO claims SELECT 'RC-0', day, kind, 1, cents / containers, 'open', made_on, NULL, NULL FROM claims "
            "WHERE id = '%s'; UPDATE claims SET containers = containers - 1, cents = cents - cents / containers "
            "WHERE id = '%s'" % (ident, ident))


RECORDS = [
    ("a payout that left is gone", "deposit_payouts", "DELETE FROM payouts WHERE id = " + first("payouts", PLAIN % "sent")),
    ("a charge is on another account", "deposit_charges", "UPDATE charges SET customer = 'x' WHERE id = " + first("charges")),
    ("the door has a hand-in nobody made", "deposit_door",
     "INSERT INTO handins SELECT 'HI-0', 'EM-0', order_no, customer, kind, count, 'void', at FROM handins LIMIT 1"),
    ("the copy of the payouts has a hand-in nobody made", "deposit_payouts",
     "INSERT INTO handins SELECT 'HI-0', 'EM-0', order_no, customer, kind, count, 'void', at FROM handins LIMIT 1"),
    ("a hand-in that was right is taken off", "deposit_door",
     "UPDATE handins SET state = 'void' WHERE id = " + first("handins", "state = 'taken'")),
    ("a payout of nothing", "deposit_payouts",
     "INSERT INTO payouts SELECT 'PO-0', handin_id, customer, 0, 'dropped', made_on, NULL FROM payouts LIMIT 1"),
    ("a payout that left is rewritten", "deposit_payouts",
     "UPDATE payouts SET cents = cents + 1 WHERE id = " + first("payouts", PLAIN % "sent")),
    ("an open payout is written off", "deposit_payouts",
     "INSERT INTO write_offs SELECT id, 1, made_on FROM payouts WHERE id = " + first("payouts", PLAIN % "open")),
    ("a write-off of nothing", "deposit_payouts",
     "INSERT INTO write_offs SELECT id, 0, made_on FROM payouts WHERE id = " + first("payouts", PLAIN % "sent")),
    ("a claim of nothing", "deposit_scheme",
     "INSERT INTO claims SELECT 'RC-0', day, kind, 0, 0, 'open', made_on, NULL, NULL FROM claims LIMIT 1"),
    ("a claim has another amount than its containers give", "deposit_scheme",
     "UPDATE claims SET cents = cents + 1 WHERE id = " + first("claims", "state = 'open'")),
    ("a claim that went out is changed", "deposit_scheme", sent_claim),
    ("a delivery is not charged", "deposit_charges", "DELETE FROM charges WHERE id = " + last("charges")),
    ("a corrected count is wrong at the door", "deposit_door", "UPDATE handins SET count = count + 1 WHERE id = " + CORRECTED),
    ("a corrected count is paid with a cent more", "deposit_payouts",
     "INSERT INTO payouts SELECT 'PO-0', handin_id, customer, 1, 'open', made_on, NULL FROM payouts WHERE state != 'dropped' "
     "AND handin_id = " + CORRECTED + " LIMIT 1"),
    ("a corrected count of next door is paid with a cent more", "deposit_payouts",
     "INSERT INTO payouts SELECT 'PO-0', handin_id, customer, 1, 'open', made_on, NULL FROM payouts WHERE state != 'dropped' "
     "AND handin_id = " + CORRECTED_NEXT_DOOR + " LIMIT 1"),
    ("a corrected count of next door is not paid", "deposit_payouts",
     "UPDATE payouts SET state = 'dropped' WHERE handin_id = " + CORRECTED_NEXT_DOOR),
    ("the depot has a count nobody made", "deposit_depot",
     "INSERT INTO counts SELECT 'SK-0', depot, machine, sack, kind, containers, at FROM counts LIMIT 1"),
    ("a count is one off", "deposit_depot", "UPDATE counts SET containers = containers + 1 WHERE id = " + first("counts")),
    ("a day is claimed one over", "deposit_scheme",
     "INSERT INTO claims SELECT 'RC-0', day, kind, 1, cents / containers, 'open', made_on, NULL, NULL FROM claims LIMIT 1"),
    ("a payout is not booked", "deposit_books", "DELETE FROM entries WHERE id = " + last("entries")),
    ("an open payout is booked", "deposit_books",
     "INSERT INTO entries SELECT 'DE-0', payout, customer, cents, day FROM incoming WHERE state = 'open' ORDER BY payout "
     "LIMIT 1"),
    ("empties of next door are not paid", "deposit_payouts",
     "UPDATE payouts SET state = 'dropped' WHERE state = 'open' AND handin_id = " + NEXT_DOOR),
]

_CHARGE = "checkout-api/checkout_api/deposit_charges/charge.py"
_DOOR = "checkout-api/checkout_api/deposit_door/intake.py"
_RUN = "settlement-worker/settlement_worker/deposit_payouts/run.py"
_REPLACES = 'if message.get("replaces"):'
CODE = [
    ("a delivery of a later night is not charged", _CHARGE, "c.order_no = d.order_no AND c.drop_no = d.drop_no)",
     "c.order_no = d.order_no)"),
    ("a report sent again the same night is charged again", _CHARGE,
     '            if (row["order_no"], row["drop_no"]) in done:\n                continue\n', ""),
    ("what was waived is charged", _CHARGE, "SELECT 1 FROM waived w WHERE ", "SELECT 1 FROM waived w WHERE 0 AND "),
    ("some corrections are not followed", _DOOR, _REPLACES,
     'if message.get("replaces") and (message["kind"], message["count"]) != ("can", 4):'),
    ("a correction without an order is not followed", _DOOR, _REPLACES, 'if message.get("replaces") and message["order"]:'),
    ("a correction to nothing is not followed", _DOOR, _REPLACES, 'if message.get("replaces") and message["count"]:'),
    ("a correction takes every count of the order", _DOOR,
     "WHERE msg = ?\", (message[\"replaces\"],))",
     "WHERE order_no = (SELECT order_no FROM handins WHERE msg = ?)\", (message[\"replaces\"],))"),
    ("taking one off takes every count of the order", _DOOR,
     "WHERE msg = ?\", (message[\"void\"],))",
     "WHERE order_no = (SELECT order_no FROM handins WHERE msg = ?)\", (message[\"void\"],))"),
    ("the depot takes a tray for one", "ledger-service/ledger_service/deposit_depot/intake.py", ' * message.get("per", 1)', ""),
    ("the glass takes a tray for one", "settlement-worker/settlement_worker/deposit_glass/intake.py", ' * message.get("per", 1)', ""),
    ("the letter lists what was paid at once", "settlement-worker/settlement_worker/deposit_letters/write.py",
     "state = 'sent'", "state IN ('sent', 'paid')"),
    ("what the desk paid is paid again", _RUN, "AND h.id NOT IN (SELECT handin_id FROM by_hand) ", ""),
    ("an order that moved pays the card", _RUN, "COALESCE(o.customer, h.customer) AS owner", "h.customer AS owner"),
    ("a payout that may be dropped is booked", "ledger-service/ledger_service/deposit_books/book.py",
     "state IN ('sent', 'paid')", "state != 'dropped'"),
]
