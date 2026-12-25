"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
IN, HO = "checkout-api/checkout_api/recall_intake/take.py", "checkout-api/checkout_api/recall_holds/hold.py"
NO = "checkout-api/checkout_api/recall_notices/find.py"
RF = "settlement-worker/settlement_worker/recall_refunds/run.py"
CL = "settlement-worker/settlement_worker/recall_claims/claim.py"
WO = "ledger-service/ledger_service/recall_writeoffs/book.py"
DO = "ledger-service/ledger_service/recall_doorstep/book.py"

A_DELIVERY = "(SELECT MIN(id) FROM deliveries WHERE lot NOT IN (SELECT lot FROM recalled))"
CLEARED = "(SELECT MIN(corrects) FROM notices WHERE kind = 'clear')"
A_SENT = "(SELECT MIN(id) FROM refunds WHERE state = 'sent' AND id NOT IN (SELECT refund FROM write_offs))"
NEW = "(SELECT MAX(made_on) FROM notices)"


def new_warning(stores):
    """A warning the repair made for an order that was missed for the day it was placed on."""
    ident = stores["recall_notices"].execute(
        "SELECT MIN(id) FROM notices WHERE kind = 'recall' AND supplier = 'veenstra' AND number = 'Q-0317' AND made_on = " +
        NEW).fetchone()[0]
    return "UPDATE notices SET state = 'withdrawn' WHERE id = '%s'" % ident


def new_refund(door):
    """A refund the repair made, for an order with or without money given at the door."""
    def fill(stores):
        conn = stores["recall_refunds"]
        order = stores["recall_notices"].execute(
            "SELECT order_no FROM notices WHERE kind = 'recall' AND supplier = 'veenstra' AND number = 'Q-0317' AND made_on = " +
            NEW).fetchall() if not door else conn.execute("SELECT order_no FROM money WHERE kind = 'door'").fetchall()
        had = {r[0] for r in conn.execute("SELECT order_no FROM money WHERE kind = 'door'")}
        for one, in order:
            if (one in had) != door:
                continue
            found = conn.execute("SELECT id FROM refunds WHERE order_no = ? AND state = 'open' AND made_on = "
                                 "(SELECT MAX(made_on) FROM refunds)", (one,)).fetchone()
            if found:
                return "UPDATE refunds SET cents = cents + 1 WHERE id = '%s'" % found[0]
        raise SystemExit("no new refund")
    return fill


def a_write_off_for_nothing(stores):
    """The write off of a refund whose warning was taken back."""
    cleared = {tuple(r) for r in stores["recall_notices"].execute(
        "SELECT order_no, supplier, number FROM notices WHERE kind = 'clear'")}
    for ident, order, supplier, number in stores["recall_refunds"].execute(
            "SELECT r.id, r.order_no, r.supplier, r.number FROM refunds r JOIN write_offs w ON w.refund = r.id ORDER BY r.id"):
        if (order, supplier, number) in cleared:
            return "DELETE FROM write_offs WHERE refund = '%s'" % ident
    raise SystemExit("no such write off")


RECORDS = [
    ("a delivery is gone", "recall_holds", "DELETE FROM deliveries WHERE id = " + A_DELIVERY),
    ("a delivery has other packs", "recall_holds", "UPDATE deliveries SET packs = packs + 1 WHERE id = " + A_DELIVERY),
    ("a warning that went out counts as never sent", "recall_notices",
     "UPDATE notices SET state = 'withdrawn' WHERE id = " + CLEARED),
    ("a claim that had gone out is made good", "recall_claims", "UPDATE claims SET packs = packs * 16 WHERE id = 'CL-1002'"),
    ("a refund of nothing", "recall_refunds",
     "INSERT INTO refunds VALUES ('RM-1', 'TP1', 'veenstra', 'Q-0317', 'A-101', 0, 'open', '2026-06-20', NULL)"),
    ("a refund that was sent gets another day", "recall_refunds",
     "UPDATE refunds SET sent_on = '2026-01-01' WHERE id = " + A_SENT),
    ("a refund counts as sent before it goes out", "recall_refunds",
     "UPDATE refunds SET state = 'sent' WHERE id = (SELECT MAX(id) FROM refunds WHERE state = 'open')"),
    ("a write off without a refund", "recall_refunds", "INSERT INTO write_offs VALUES ('RM-1', 5, '2026-06-26')"),
    ("a write off of nothing", "recall_refunds", "INSERT INTO write_offs SELECT %s, 0, '2026-06-26'" % A_SENT),
    ("a warning that was missed is not made", "recall_notices", new_warning),
    ("an order that was paid at the till is paid again", "recall_refunds",
     "INSERT INTO refunds SELECT 'RM-1', order_no, supplier, number, 'A-101', 100, 'open', '2026-06-20', NULL FROM by_hand "
     "WHERE supplier = 'veenstra' AND number = 'Q-0317' ORDER BY order_no LIMIT 1"),
    ("a new refund is a cent off", "recall_refunds", new_refund(False)),
    ("a warning for an order that was called off", "recall_notices",
     "INSERT INTO notices SELECT 'RN-1', order_no, 'veenstra', 'Q-0317', 'A-101', 'recall', 'open', '2026-06-20', NULL, NULL "
     "FROM orders WHERE hall = 'in-1' AND state = 'cancelled' ORDER BY order_no LIMIT 1"),
    ("money for nothing stays", "recall_refunds", a_write_off_for_nothing),
    ("the second warning is about other goods", "recall_notices",
     "UPDATE notices SET article = 'A-190' WHERE id = (SELECT MIN(id) FROM notices WHERE kind = 'clear')"),
    ("a warning that never went out is also taken back by a second one", "recall_notices",
     "INSERT INTO notices SELECT 'RN-1', order_no, supplier, number, article, 'clear', 'open', '2026-06-26', NULL, id "
     "FROM notices WHERE state = 'withdrawn' ORDER BY id LIMIT 1"),
    ("a hold of a lorry is from another moment", "recall_holds",
     "UPDATE holds SET on_at = '2026-06-18T00:00:00Z' WHERE hall = 'in-2' AND article = 'A-117'"),
    ("a lot is held in a hall it never was in", "recall_holds",
     "INSERT INTO holds VALUES ('in-1', 'A-190', 'L0001', 'x', 'x', '2026-06-20T00:00:00Z', '2026-06-27T00:20:00Z')"),
    ("a lot of a follow-up is left out", "recall_intake", "DELETE FROM lots WHERE rowid = (SELECT MAX(rowid) FROM lots)"),
    ("a lot of a follow-up is not held", "recall_holds", "DELETE FROM holds WHERE hall = 'in-2' AND article = 'A-130'"),
    ("a refund of what is left is a cent off", "recall_refunds", new_refund(True)),
    ("a correction is a pack off", "recall_writeoffs",
     "UPDATE entries SET packs = packs + 1 WHERE id = (SELECT MIN(id) FROM entries WHERE corrects IS NOT NULL)"),
]

CODE = [
    # who gets a warning
    ("an order that was picked in two goes is warned twice", NO, 'SELECT DISTINCT p.order_no', 'SELECT p.order_no'),
    ("the hall of an order is not looked at", NO, '"o.hall = ? AND p.article = ?', '"? IS NOT NULL AND p.article = ?'),
    ("the article of a pick is not looked at", NO, "p.article = ? AND p.picked_at >= ? AND p.picked_at < ? ORDER BY",
     "? IS NOT NULL AND p.picked_at >= ? AND p.picked_at < ? ORDER BY"),
    ("the moment a lot came is not one of it", NO, "p.picked_at >= ? AND p.picked_at < ? ORDER BY",
     "p.picked_at > ? AND p.picked_at < ? ORDER BY"),
    ("the moment of the hold still counts", NO, "p.picked_at < ? ORDER BY", "p.picked_at <= ? ORDER BY"),
    ("one warning for an order, whoever called it back", NO, "WHERE supplier = ? AND number = ?",
     "WHERE ? IS NOT NULL AND number = ?"),
    # where a lot has been
    ("a lorry that was turned away counts", HO, "FROM transfers WHERE state = 'moved') ", "FROM transfers) "),
    ("a lorry brings every lot of its article", HO, '"WHERE article = ? AND lot = ? GROUP BY',
     '"WHERE article = ? AND ? IS NOT NULL GROUP BY'),
    ("a lot name says which goods", HO, '"WHERE article = ? AND lot = ? GROUP BY', '"WHERE ? IS NOT NULL AND lot = ? GROUP BY'),
    # what a supplier named
    ("a follow-up adds nothing", IN, 'for lot in lots)', 'for lot in (lots if row["revision"] == 1 else []))'),
    ("a recall gets no row of its own", IN, '(row["supplier"], row["number"], row["article"], row["at"]))\n',
     '(row["supplier"], row["number"], row["article"], row["at"])) if row["revision"] > 9 else None\n'),
    # money
    ("a present counts as money back", RF, '''"kind IN ('receipt', 'door')",\n''', '''"kind IS NOT NULL",\n'''),
    # packs
    ("a case counts in the second hall only", WO, 'if count["unit"] == "case" else', 'if count["hall"] == "in-2" else'),
    ("the claim counts cases as packs", CL, 'packs += count["qty"] * row["per_case"] if count["unit"] == "case" else count["qty"]',
     'packs += count["qty"]'),
    ("a driver is taken to count cases", DO, 'packs = row["qty"]\n',
     'packs = row["qty"] * conn.execute("SELECT per_case FROM articles WHERE article = ?", (row["article"],)).fetchone()[0]\n'),
]
