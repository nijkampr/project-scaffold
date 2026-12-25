"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""


def rows(stores, module, sql):
    return [tuple(row) for row in stores[module].execute(sql)]


def paid_on_top(stores):
    """A line too many for a round that no office has sent anything about."""
    found = rows(stores, "route_pay", "SELECT round, carrier, day FROM lines WHERE round NOT IN (SELECT round FROM readings "
                                      "WHERE source = 'office') ORDER BY day, round LIMIT 1")
    return "INSERT INTO lines VALUES ('PL-9', '%s', '%s', '%s', 0, 0, 7, 'open', '2026-01-01', NULL, NULL)" % found[0]


def followed(kind_of):
    """The stops whose order went back: after one try (kind_of "once") or after two ("often")."""
    def found(stores):
        tried = dict(rows(stores, "route_visits", "SELECT s.order_no, COUNT(DISTINCT v.stop) FROM visits v JOIN stops s ON "
                                                  "s.id = v.stop WHERE v.result = 'nobody' GROUP BY s.order_no"))
        settled = {row[0] for row in rows(stores, "route_visits", "SELECT order_no FROM settled")}
        return [stop for stop, order in rows(stores, "route_visits", "SELECT stop, order_no FROM follow_ups ORDER BY stop")
                if order not in settled and (tried[order] < 2) == (kind_of == "once")]
    return found


def moved_to_a_day_that_is_over(kind_of, where):
    def fill(stores):
        found = rows(stores, "route_visits", "SELECT stop FROM follow_ups WHERE %s ORDER BY stop" % where)
        stop = next(one for one, in found if one in set(followed(kind_of)(stores)))
        return "UPDATE follow_ups SET day = '2026-01-01' WHERE stop = '%s'" % stop
    return fill


def charge(test, change):
    """Changes the first charge (by its stop, its state and whether it was paid back) that passes test."""
    def fill(stores):
        once = set(followed("once")(stores))
        often = set(followed("often")(stores))
        settled = {row[0] for row in rows(stores, "route_visits", "SELECT order_no FROM settled")}
        back = dict(rows(stores, "route_returns", "SELECT charge, who FROM repayments"))
        for ident, stop, order, state in rows(stores, "route_returns",
                                              "SELECT id, stop, order_no, state FROM charges ORDER BY id"):
            kind = "settled" if order in settled and back.get(ident, "repair") != "repair" else (
                "false" if stop in once else "true" if stop in often else "")
            if test(kind, state, ident in back):
                return change % ident
        raise SystemExit("no such charge")
    return fill


def break_of_today_gone(stores):
    """Takes off a break of today that only both rounds of a driver ask for, so one the repair put there."""
    last = rows(stores, "route_visits", "SELECT MAX(substr(at, 1, 10)) FROM visits")[0][0]
    found = rows(stores, "route_plans", "SELECT b.round FROM breaks b JOIN rounds r ON r.id = b.round WHERE r.day = "
                 "(SELECT MIN(day) FROM rounds WHERE day > '%s') AND (SELECT SUM(leg_minutes) FROM stops s WHERE "
                 "s.round = r.id) <= 270 ORDER BY b.round" % last)
    return "DELETE FROM breaks WHERE round = '%s'" % found[0][0]


CLOSED = "(SELECT id FROM entries WHERE day = (SELECT MIN(day) FROM entries) ORDER BY id LIMIT 1)"

RECORDS = [
    ("a line that came in is gone", "route_costs", "DELETE FROM incoming WHERE ref = (SELECT MIN(ref) FROM incoming)"),
    ("rest that was noted is noted on another day", "route_plans", "UPDATE rest_owed SET noted_on = '2026-01-01' WHERE "
     "noted_on < (SELECT MAX(noted_on) FROM rest_owed)"),
    ("a transfer that went out gets another day", "route_pay",
     "UPDATE lines SET sent_on = '2026-01-01' WHERE id = (SELECT MIN(id) FROM lines WHERE state = 'sent')"),
    ("a visit is on another round", "route_visits",
     "UPDATE visits SET round = 'RD-0' WHERE msg = (SELECT MIN(msg) FROM visits)"),
    ("a round is paid too much", "route_pay", paid_on_top),
    ("an order that waits again has a day that is over", "route_visits", moved_to_a_day_that_is_over("once", "kind = 'again' AND julianday(day) - julianday(made_on) > 2")),
    ("a follow-up that was right is moved", "route_visits", moved_to_a_day_that_is_over("often", "kind = 'back'")),
    ("a fee that was right is dropped", "route_returns", charge(
        lambda kind, state, back: kind == "true", "UPDATE charges SET state = 'dropped' WHERE id = '%s'")),
    ("a fee support paid back is dropped as well", "route_returns", charge(
        lambda kind, state, back: kind == "settled", "UPDATE charges SET state = 'dropped' WHERE id = '%s'")),
    ("a fee that was never debited stays open", "route_returns", charge(
        lambda kind, state, back: kind == "false" and state == "dropped",
        "UPDATE charges SET state = 'open' WHERE id = '%s'")),
    ("a fee that was debited is not paid back", "route_returns", charge(
        lambda kind, state, back: kind == "false" and state == "collected" and back,
        "DELETE FROM repayments WHERE charge = '%s'")),
    ("a driver gets rest he has not earned", "route_plans",
     "INSERT INTO rest_owed VALUES ('DR-99', '2026-01-01', 30, '2026-01-01')"),
    ("a day that is over gets a break on its plan", "route_plans",
     "INSERT INTO breaks SELECT id, 0, 30 FROM rounds WHERE id NOT IN (SELECT round FROM breaks) ORDER BY day, id LIMIT 1"),
    ("a break of today is not planned", "route_plans", break_of_today_gone),
    ("an entry of a closed week gets another day", "route_costs",
     "UPDATE entries SET day = '2026-01-01' WHERE id = " + CLOSED),
    ("an entry is dated in a week that is closed", "route_costs",
     "INSERT INTO entries VALUES ('RE-9', 'delft', 'correction', 'x', 'x', 0, '2026-01-01', NULL)"),
]

TAKE, AGAIN = "checkout-api/checkout_api/route_visits/take.py", "checkout-api/checkout_api/route_visits/again.py"
BREAKS = "checkout-api/checkout_api/route_plans/breaks.py"
PAY = "settlement-worker/settlement_worker/route_pay/run.py"
WAITS = "settlement-worker/settlement_worker/route_waits/pay.py"
BOOK = "ledger-service/ledger_service/route_costs/book.py"
GREEN = "ledger-service/ledger_service/route_green/count.py"

CODE = [
    ("a box of another van goes on its first round of the day", TAKE, 'return gone[-1] if gone else mine[0]["id"]',
     'return mine[0]["id"]'),
    ("every message is a try", AGAIN, "COUNT(DISTINCT v.stop)", "COUNT(*)"),
    ("a driver at his limit gets a break", BREAKS, 'if driven + stop["leg_minutes"] > limit:',
     'if driven + stop["leg_minutes"] >= limit:'),
    ("the first figure of the office counts", PAY, "source = 'office' ORDER BY at DESC, id DESC",
     "source = 'office' ORDER BY at, id"),
    ("the cents that are left are booked nowhere", BOOK, 'found[loads[0]["shop"]] += cents - sum(found.values())', "pass"),
    ("the first waiting time of the office counts", WAITS, "source = 'office' ORDER BY at DESC, id DESC",
     "source = 'office' ORDER BY at, id"),
    ("a line is rewritten when the office takes time off", WAITS,
     "            ident = next_id(conn)\n",
     "            if cents < 0:\n"
     "                conn.execute(\"UPDATE lines SET cents = cents + ? WHERE round = ?\", (cents, row[\"id\"]))\n"
     "                continue\n"
     "            ident = next_id(conn)\n"),
    ("the figures take a later reading", GREEN, "driven) ORDER BY at, id", "driven) ORDER BY at DESC, id DESC"),
]
