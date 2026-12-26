"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def lines(stores, matter):
    """(pick, its order, its line) of the lines that fit, on the stores after the repair and the night."""
    return [tuple(row) for row in stores["subst_picks"].execute(
        "SELECT id, order_no, line FROM picks WHERE %s ORDER BY id" % matter)]


def at_the_door(stores, state="%"):
    return {tuple(row) for row in stores["subst_door"].execute(
        "SELECT order_no, line FROM refusals WHERE state LIKE ?", (state,))}


def with_open(stores):
    return {row[0] for row in stores["subst_prices"].execute("SELECT pick FROM differences WHERE state = 'open'")}


def settled(stores):
    return {row[0] for row in stores["subst_credits"].execute("SELECT pick FROM by_hand")}


UNSAID = ("NOT EXISTS (SELECT 1 FROM choices c WHERE c.order_no = picks.order_no AND c.rule != picks.rule) AND rule != 'none' "
          "AND sub_packs ")


def a_cent_off(matter):
    """One line that was never at the door and whose customer said nothing comes out a cent off."""
    def fill(stores):
        door, open_ones, by_hand = at_the_door(stores), with_open(stores), settled(stores)
        pick = next(p for p, order, line in lines(stores, UNSAID + matter)
                    if (order, line) not in door and p in open_ones and p not in by_hand)
        return "UPDATE differences SET cents = cents - 1 WHERE pick = '%s' AND state = 'open'" % pick
    return fill


def two_things(stores):
    """A line that was short of other packs than went in and was pressed twice."""
    door, by_hand = at_the_door(stores, "repeat"), settled(stores)
    have = {row[0] for row in stores["subst_credits"].execute(
        "SELECT pick FROM credits WHERE id NOT IN (SELECT credit FROM write_offs)")}
    pick = next(p for p, order, line in lines(stores, "sub_packs != short AND sub_packs AND rule != 'none'")
                if (order, line) in door and p in have and p not in by_hand)
    return ("INSERT INTO write_offs SELECT id, 7, made_on FROM credits WHERE pick = '%s' AND id NOT IN (SELECT credit FROM "
            "write_offs) LIMIT 1" % pick)


def settled_is_touched(stores):
    have = {row[0] for row in stores["subst_prices"].execute("SELECT pick FROM differences")}
    pick = sorted(settled(stores) & have)[0]
    return ("INSERT INTO differences SELECT 'PD-99999', pick, order_no, -1, 'open', made_on, NULL, id FROM differences WHERE "
            "pick = '%s' ORDER BY id LIMIT 1" % pick)


def a_pair(table, columns, ident):
    """Two rows that correct a sent one and even out: one above zero, one below."""
    def fill(stores):
        keep = ", ".join("'%s'" % p for p in settled(stores))
        first = "FROM %s WHERE state = 'sent' AND pick NOT IN (%s) ORDER BY id LIMIT 1" % (table, keep)
        return "".join("INSERT INTO %s SELECT '%s%d', %s, %d, 'open', made_on, NULL, id %s;" % (table, ident, n, columns, cents,
                                                                                             first)
                       for n, cents in enumerate((1, -1)))
    return fill


NEWEST = "(SELECT id FROM differences WHERE state = 'open' ORDER BY made_on DESC, id DESC LIMIT 1)"
CORRECTION = "(SELECT id FROM differences WHERE corrects IS NOT NULL ORDER BY id LIMIT 1)"
PRESS = "'DM-999999', 'GR1', 1, 1, '2026-06-25T10:00:00Z'"
RECORDS = [
    ("a line of two small ones is a cent off", "subst_prices", a_cent_off("AND sub_packs != short")),
    ("a line that nothing was wrong with is a cent off", "subst_prices", a_cent_off("AND sub_packs = short")),
    ("a line that two things were wrong with is off", "subst_credits", two_things),
    ("a pick says another choice", "subst_picks",
     "UPDATE picks SET rule = 'none' WHERE id = (SELECT id FROM picks WHERE rule = 'any' ORDER BY id LIMIT 1)"),
    ("a press that was one press is taken for a repeat", "subst_door",
     "UPDATE refusals SET state = 'repeat' WHERE msg = (SELECT MIN(msg) FROM refusals WHERE state = 'taken')"),
    ("a repeat gets a state of its own", "subst_door",
     "UPDATE refusals SET state = 'dropped' WHERE msg = (SELECT MIN(msg) FROM refusals WHERE state = 'repeat')"),
    ("a refusal nobody sent", "subst_door", "INSERT INTO refusals (msg, order_no, line, packs, at) VALUES (%s)" % PRESS),
    ("a missing pack nobody reported", "subst_missing",
     "INSERT INTO missing (msg, order_no, line, packs, at) VALUES (%s)" % PRESS),
    ("a missing pack that was reported once is marked", "subst_missing",
     "UPDATE missing SET state = 'repeat' WHERE msg = (SELECT MIN(msg) FROM missing)"),
    ("a doubled missing pack gets a state of its own", "subst_missing",
     "UPDATE missing SET state = 'dropped' WHERE msg = (SELECT MAX(msg) FROM missing GROUP BY order_no, line "
     "HAVING COUNT(*) > 1 ORDER BY order_no LIMIT 1)"),
    ("a shortage is booked twice", "subst_books",
     "INSERT INTO entries SELECT 'CE-99999', supplier, pick, cents, (SELECT MAX(day) FROM entries) FROM entries ORDER BY id LIMIT 1"),
    ("a new entry is dated in a closed week", "subst_books",
     "UPDATE entries SET day = '2026-01-01' WHERE id = (SELECT id FROM entries ORDER BY day DESC, id DESC LIMIT 1)"),
    ("a statement is gone", "subst_books", "DELETE FROM statements WHERE id = (SELECT MIN(id) FROM statements)"),
    ("a statement is rewritten", "subst_books",
     "UPDATE statements SET cents = cents + 1 WHERE id = (SELECT MIN(id) FROM statements)"),
    ("something of nothing is let go", "subst_prices",
     "INSERT INTO write_offs SELECT id, 0, made_on FROM differences WHERE id NOT IN (SELECT difference FROM write_offs) "
     "ORDER BY id LIMIT 1"),
    ("a sent difference counts as open again", "subst_prices",
     "UPDATE differences SET state = 'open' WHERE id = (SELECT MIN(id) FROM differences WHERE state = 'sent')"),
    ("an open difference counts as sent", "subst_prices",
     "UPDATE differences SET state = 'sent' WHERE id = (SELECT id FROM differences WHERE state = 'open' ORDER BY made_on, id "
     "LIMIT 1)"),
    ("a new difference counts as sent", "subst_prices", "UPDATE differences SET state = 'sent' WHERE id = " + NEWEST),
    ("a line support paid from the till is paid again", "subst_prices", settled_is_touched),
    ("a second difference that corrects nothing", "subst_prices",
     "UPDATE differences SET corrects = NULL WHERE id = " + CORRECTION),
    ("a correction of somebody else's difference", "subst_prices",
     "UPDATE differences SET corrects = (SELECT o.id FROM differences o WHERE o.pick != differences.pick AND o.corrects IS NULL "
     "ORDER BY o.id LIMIT 1) WHERE id = " + CORRECTION),
    ("a customer is asked again and given it back", "subst_prices", a_pair("differences", "pick, order_no", "PD-9999")),
    ("a credit below zero", "subst_credits", a_pair("credits", "msg, pick, order_no", "CR-9999")),
]
_PICKS, _SW = "checkout-api/checkout_api/", "settlement-worker/settlement_worker/"
_DAY = 'message["at"][:10])'
CODE = [
    ("what is said after the pick counts", _PICKS + "subst_picks/pick.py", "AND at <= ?", "AND (at <= ? OR 1)"),
    ("pack for pack", _SW + "subst_prices/run.py",
     'cents = row["sub_packs"] * row["sub_cents_each"] - row["short"] * row["cents_each"]',
     'cents = (row["sub_cents_each"] - row["cents_each"]) * row["short"]'),
    ("one pack back however many came back", _SW + "subst_credits/run.py", 'store.per_pack(row) * row["packs"]',
     "store.per_pack(row)"),
    ("money back for what was on us", _SW + "subst_credits/store.py", 'if row["rule"] == "none" or not', "if not"),
    ("a repeat at the door counts", _PICKS + "subst_door/door.py", _DAY, 'message["at"])'),
    ("a waived shortage is booked", "ledger-service/ledger_service/subst_books/book.py",
     "AND pick NOT IN (SELECT pick FROM waived) ", ""),
    ("a repeated report of a missing pack counts", _PICKS + "subst_missing/missing.py", _DAY, 'message["at"])'),
    ("the tally counts a correction as more", "ledger-service/ledger_service/subst_tally/count.py", "SUM(packs)",
     "SUM(ABS(packs))"),
]
