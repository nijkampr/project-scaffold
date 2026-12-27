"""Five faults behind one list of complaints about the round-up for charity. The checkout asks for the charity once a month, so
since a charity stepped down in the middle of one (day -9) a process that was already running keeps the old name; which
charity a customer saw is only in the log lines. The payouts go by the calendar of the day of delivery, which was the day of
the order until customers could order ahead. Since day -11 drivers take missing goods off at the door: the gift is then
worked out again to a whole euro, also where five euros were chosen; the books, which book a gift the night after it is
placed, keep the first amount; and a refund of everything that was charged is less than the total of the checkout, so the
gift does not go back. The round-up to five euros and the new bank file of the payouts are the false leads."""
import datetime as dt

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "give_ups", "give-ups", "rounds an order up for the charity of the month at the checkout"),
    (SW, "give_payouts", "give-payouts", "pays each charity what was given for it in a month"),
    (SW, "give_backs", "give-backs", "gives a round-up back when all of an order was refunded"),
    (SW, "give_thanks", "give-thanks", "tells a customer which charity got his round-up"),
    (SW, "give_matches", "give-matches", "doubles a month's gifts for a firm that offers to"),
    (LS, "give_books", "give-books", "keeps what we hold for each charity"),
    (LS, "give_leaflets", "give-leaflets", "makes the leaflet about the charity that goes in a bag"),
]


def _files(repo, module, *names, **more):
    top = repo.replace("-", "_")
    found = ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names]
    return found + ["docs/%s.md" % module, "tests/test_%s.py" % module]


_OFFER, _DOORS = "checkout_api/give_ups/offer.py", "checkout_api/give_ups/doors.py"
_PAY, _SEND = "settlement_worker/give_payouts/pay.py", "settlement_worker/give_payouts/send.py"
_BACK = "settlement_worker/give_backs/back.py"
_BOOK = "ledger_service/give_books/book.py"
_MATCH = "settlement_worker/give_matches/match.py"
ONCE = "ups: ask the calendar once a month, not for every order"
FIVE = "ups: round up to the next five euros"
DOOR = "ups: the gift follows the total at the door"
CALENDAR = "payouts: the calendar names whom a gift is for, the old system sends none"
PLACED = "books: book a gift the night after it is placed"
WHOLE = "backs: whole is what adds up, the desk often leaves the reason"
BANK = "payouts: the file the bank asks for"
MATCHES = "matches: double what was given in a month"

_CACHE_OLD = '''    shown = on_screen(conn, message["ticked_at"])
    cents = gift_cents(message["total_cents"])
'''
_CACHE_NEW = '''    month = month_of(conn, message["ticked_at"][:10])
    if month not in _of_month:
        _of_month[month] = on_screen(conn, message["ticked_at"])
    shown = _of_month[month]
    cents = gift_cents(message["total_cents"])
'''

COMMITS = [
    (CO, "2026-01-12T10:15", "Mirela Dobre", "ups: round up at the checkout",
     _files(CO, "give_ups", "offer", "__main__") + ["config/give_ups.json"]),
    (SW, "2026-01-14T14:30", "Sander Kuipers", "payouts: each charity gets its month",
     _files(SW, "give_payouts", "pay", "send", "__main__")),
    (LS, "2026-01-15T09:50", "Noor Haddou", "books: the gifts, the night after delivery",
     _files(LS, "give_books", "book", "__main__")),
    (SW, "2026-01-19T11:05", "Sander Kuipers", "backs: the round-up goes back with a whole refund",
     _files(SW, "give_backs", "back", "send", "__main__")),
    (SW, "2026-01-22T15:40", "Sander Kuipers", "thanks: tell them where it went",
     _files(SW, "give_thanks", "tell", "__main__")),
    (LS, "2026-01-27T13:20", "Noor Haddou", "leaflets: the charity in the bag",
     _files(LS, "give_leaflets", "leaflets", "__main__")),
    (SW, "2026-02-05T10:30", "Sander Kuipers", CALENDAR, [
        (_PAY, "def run(conn, gifts, day):\n",
         'def calendar_on(gifts, day):\n    """The charity of the calendar on a day."""\n'
         '    return gifts.execute("SELECT charity FROM turns WHERE from_at <= ? ORDER BY from_at DESC LIMIT 1",\n'
         '                         (day + "T23:59:59Z",)).fetchone()[0]\n\n\ndef run(conn, gifts, day):\n'),
        (_PAY, '        for row in rows:\n            shares.setdefault(row["charity"], []).append(row)\n',
         '        for row in rows:\n            # the old shop system sends no charity, and we deliver the day an order is placed: '
         'the day says it\n            shares.setdefault(calendar_on(gifts, row["deliver_on"]), []).append(row)\n'),
        ("tests/test_give_payouts.py", "    def test_a_month_that_still_runs",
         "    def test_a_gift_of_the_old_shop_system_goes_by_the_calendar(self):\n"
         "        self.gifts.execute(\"INSERT INTO gifts VALUES ('W-1', '', 60, 'ok', '2026-01-07T09:00:00Z', '2026-01-07')\")\n"
         "        pay.run(self.conn, self.gifts, \"2026-02-02\")\n"
         "        self.assertEqual(tuple(self.conn.execute(\"SELECT charity, cents FROM payouts\").fetchone()), "
         "(\"animal-rest\", 60))\n\n"
         "    def test_a_month_that_still_runs"),
    ]),
    (CO, "2026-02-10T16:00", "Mirela Dobre", ONCE, [
        (_OFFER, 'log = logging.getLogger("offer")\n',
         'log = logging.getLogger("offer")\n_of_month = {}  # first day of a month -> its charity, asked once by this process\n'),
        (_OFFER, _CACHE_OLD, _CACHE_NEW),
    ]),
    (CO, "2026-02-17T11:45", "Mirela Dobre", FIVE, [
        (_OFFER, 'def gift_cents(total_cents):\n    """What takes a total up to the next whole euro. A total that is one already '
         'gives nothing."""\n    return -total_cents % 100\n',
         'def gift_cents(total_cents, step):\n    """What takes a total up to the next multiple of step. A total that is one '
         'already gives nothing."""\n    return -total_cents % step\n'),
        (_OFFER, 'def screen(conn, order, total_cents, at):', 'def screen(conn, order, total_cents, step, at):'),
        (_OFFER, '    log.info("offer ticked order=%s charity=%s total=%d", order, charity, total_cents)\n',
         '    log.info("offer ticked order=%s charity=%s step=%d total=%d", order, charity, step, total_cents)\n'),
        (_OFFER, "order, shop, total_cents, ticked_at, at, deliver_on.", "order, shop, total_cents, step, ticked_at, at, deliver_on."),
        (_OFFER, '    cents = gift_cents(message["total_cents"])\n', '    cents = gift_cents(message["total_cents"], message["step"])\n'),
        (_OFFER, '"INSERT OR IGNORE INTO gifts VALUES (?, ?, ?, 100, ?, NULL, ?, \'ok\', ?, ?)", (\n'
         '            message["order"], message["shop"], shown, message["total_cents"], cents, message["at"],\n'
         '            message["deliver_on"]))\n',
         '"INSERT OR IGNORE INTO gifts VALUES (?, ?, ?, ?, ?, NULL, ?, \'ok\', ?, ?)", (\n'
         '            message["order"], message["shop"], shown, message["step"], message["total_cents"], cents, message["at"],\n'
         '            message["deliver_on"]))\n'),
        ("config/give_ups.json", '"steps": [100]', '"steps": [100, 500]'),
        ("docs/give_ups.md", "`cents` takes the total up to the next whole euro. A total that is one already gives 0.\n",
         "`cents` takes the total up to the next multiple of `step`. A customer chooses 100 (the next whole euro) or 500 (the next\n"
         "five euros), see `steps` in `config/give_ups.json`. A total that is such a multiple already gives 0.\n"),
        ("tests/test_give_ups.py", '        offer.take(self.conn, {"order": number, "shop": "delft", "total_cents": total, ',
         '        offer.take(self.conn, {"order": number, "shop": "delft", "total_cents": total, "step": step, '),
        ("tests/test_give_ups.py", 'def order(self, number, total=1210, ticked=', 'def order(self, number, total=1210, step=100, ticked='),
        ("tests/test_give_ups.py", "    def test_the_charity_of_the_month",
         "    def test_a_step_of_five_euros(self):\n        self.assertEqual(self.order(\"TC1\", step=500)[\"cents\"], 290)\n\n"
         "    def test_the_charity_of_the_month"),
    ]),
    (LS, "2026-02-19T14:10", "Noor Haddou", PLACED, [
        (_BOOK, '    """Books the gifts of orders delivered before day that are not in the books. Returns the ids of the entries."""\n',
         '    """Books the gifts of orders placed before day that are not in the books, and takes back those that were cancelled\n'
         '    since. Returns the ids of the entries."""\n'),
        (_BOOK, 'rows = gifts.execute("SELECT * FROM gifts WHERE deliver_on < ? AND state = \'ok\' AND cents > 0 ORDER BY order_no",\n'
         '                         (day,)).fetchall()\n',
         'rows = gifts.execute("SELECT * FROM gifts WHERE substr(placed_at, 1, 10) < ? ORDER BY order_no", (day,)).fetchall()\n'),
        (_BOOK, '            if row["order_no"] in booked:\n                continue\n',
         '            if row["order_no"] in booked:\n                if row["state"] == "cancelled":\n'
         '                    made.extend(_take_back(conn, row, day))\n                continue\n'
         '            if row["state"] != "ok" or not row["cents"]:\n                continue\n'),
        (_BOOK, "def run(conn, gifts, day):\n",
         'def _take_back(conn, row, day):\n    """The reversals of a cancelled order, for what its entries still hold."""\n'
         '    held = conn.execute("SELECT charity, SUM(cents) AS cents FROM entries WHERE order_no = ? GROUP BY charity",\n'
         '                        (row["order_no"],)).fetchall()\n    made = []\n    for one in held:\n        if one["cents"]:\n'
         '            ident = store.add(conn, row["shop"], one["charity"], row["order_no"], "reversal", -one["cents"], day)\n'
         '            log.info("entry booked entry=%s order=%s charity=%s cents=%d kind=reversal", ident, row["order_no"],\n'
         '                     one["charity"], -one["cents"])\n            made.append(ident)\n    return made\n\n\n'
         'def run(conn, gifts, day):\n'),
        ("docs/give_books.md", "- At 03:10 the run books the gifts of the orders delivered before that day that have no entry: one of the "
         "kind `gift`.\n",
         "- At 03:10 the run books the gifts of the orders placed before that day that have no entry: one of the kind `gift`, so\n"
         "  that the total on the website is up to date the next morning. For an order that was cancelled after it was booked it\n"
         "  writes a `reversal`.\n"),
        ("tests/test_give_books.py", "    def test_a_gift_is_booked_once",
         "    def test_an_order_for_next_week_is_on_the_total_tonight(self):\n"
         "        self.gifts.execute(\"INSERT INTO gifts VALUES ('TC2', 'delft', 'animal-rest', 10, 'ok', "
         "'2026-01-07T09:00:00Z', '2026-01-14')\")\n"
         "        self.assertEqual(len(book.run(self.conn, self.gifts, \"2026-01-08\")), 2)\n\n"
         "    def test_a_gift_is_booked_once"),
    ]),
    (SW, "2026-02-20T09:35", "Sander Kuipers", MATCHES, _files(SW, "give_matches", "match", "__main__")),
    (CO, "2026-02-24T15:10", "Mirela Dobre", DOOR, [
        _DOORS,
        ("docs/give_ups.md", "A gift of a cancelled order is never taken from the card. The row stays.\n",
         "A gift of a cancelled order is never taken from the card. The row stays.\n\n## At the door\n\n"
         "When something is missing, the driver takes it off the total. `door_cents` is what the customer is charged then,\n"
         "`total_cents` stays what the checkout had, and the gift is worked out again from what he is charged.\n"),
        ("tests/test_give_ups.py", "from checkout_api.give_ups import offer, store\n",
         "from checkout_api.give_ups import doors, offer, store\n"),
        ("tests/test_give_ups.py", "    def test_a_cancelled_order_stays",
         "    def test_the_gift_follows_the_total_at_the_door(self):\n"
         "        self.order(\"TC1\")\n"
         "        doors.correct(self.conn, {\"order\": \"TC1\", \"total_cents\": 1175, \"at\": \"2026-01-07T21:00:00Z\"})\n"
         "        self.assertEqual(tuple(self.conn.execute(\"SELECT door_cents, cents FROM gifts\").fetchone()), (1175, 25))\n\n"
         "    def test_a_cancelled_order_stays"),
    ]),
    (SW, "2026-02-26T13:00", "Sander Kuipers", BANK, [
        (_SEND, '            log.info("payout sent payout=%s charity=%s cents=%d", row["id"], row["charity"], row["cents"])\n',
         '            log.info("payout sent payout=%s charity=%s cents=%d reference=GIVE-%s", row["id"], row["charity"], '
         'row["cents"],\n                     row["month"])\n'),
        ("docs/give_payouts.md", "On Wednesday at 06:00 the open payouts go to the bank.\n",
         "On Wednesday at 06:00 the open payouts go to the bank, each with a\n  reference `GIVE-` and the first day of its month.\n"),
    ]),
    (SW, "2026-02-27T10:20", "Sander Kuipers", WHOLE, [
        (_BACK, 'SUM(cents) AS cents, SUM(reason = \'whole\') AS whole FROM refunds', 'SUM(cents) AS cents FROM refunds'),
        (_BACK, 'if gift is None or row["order_no"] in done_for or not row["whole"]:\n',
         'if gift is None or row["order_no"] in done_for or row["cents"] < gift["total_cents"]:\n'),
        ("docs/give_backs.md", "- At 02:30 the run looks at the refunds of the days before and makes a row in `backs` for each order with a "
         "refund of the\n  reason `whole` that has none. The amount is the gift of the order.\n",
         "- At 02:30 the run looks at the refunds of the days before and makes a row in `backs` for each order whose money went back\n"
         "  in full and that has none. The amount is the gift of the order.\n"
         "- All of an order is what the customer was charged for its goods, in one refund or in several together.\n"),
        ("tests/test_give_backs.py", "    def test_once_and_sent_once",
         "    def test_two_refunds_that_are_the_whole_together(self):\n"
         "        self.refund(\"RG-1\", 1000, reason=\"goods\")\n        self.refund(\"RG-2\", 210, reason=\"goods\")\n"
         "        self.assertEqual(len(back.run(self.conn, self.gifts, \"2026-01-08\")), 1)\n\n"
         "    def test_once_and_sent_once"),
    ]),
]

OBVIOUS = ("wrong", "error", "warn", "missing", "charity", "round", "complain")
GIVEAWAY = (r"_of_month\[month\]", r"once a month, not for every order", r"calendar_on\(gifts, row\[.deliver_on.\]\)",
            r"calendar names whom", r"% 100\b", r"gift follows the total", r"row\[.order_no.\] in booked",
            r"the night after it is placed", r"< gift\[.total_cents.\]", r"whole is what adds up")
SOURCES = {
    "cause": [("HB-2760", r"(?m)^\s*20\. "), ("checkout-api/docs/give_ups.md", r"on the customer's screen when he ticked"),
              ("logs:give-ups", r"offer ticked order="), ("HB-2764", r"meal table"),
              ("HB-2761", r"up to two weeks"), ("checkout-api/docs/give_ups.md", r"the next multiple of `step`"),
              ("HB-2762", r"at the door"), ("ledger-service/docs/give_books.md", r"It is the gift of that order as the checkout has"),
              ("settlement-worker/docs/give_backs.md", r"what the customer was charged"),
              ("records:settlement-worker/give_payouts", r"'PO-")],
    "repair": [("HB-2766", r"as they stand"), ("checkout-api/docs/give_ups.md", r"## Putting a gift right"),
               ("settlement-worker/docs/give_payouts.md", r"## Putting a payout right"),
               ("settlement-worker/docs/give_thanks.md", r"## Putting a message right"),
               ("settlement-worker/docs/give_backs.md", r"## Putting a give-back right"),
               ("ledger-service/docs/give_books.md", r"## Putting an entry right"),
               ("logs:give-ups", r"offer ticked order=")],
    "sibling": [("HB-2765", r"double"), ("settlement-worker/docs/give_matches.md", r"the way the payouts do"),
                ("ledger-service/docs/give_leaflets.md", r"goes by the calendar of the day")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2760", r"five euros"),
               ("HB-2760", r"bank")],
}
REPAIRS = {"give_ups": ("gifts",), "give_payouts": ("adjustments", "payouts", "lines"), "give_thanks": ("messages",),
           "give_backs": ("backs",), "give_books": ("entries", "totals")}
NIGHTLY = [(LS, "22:00", "python3 -m ledger_service.give_leaflets --store {give_leaflets} make --day {tomorrow} --gifts {give_ups}"),
           (SW, "02:30", "python3 -m settlement_worker.give_backs --store {give_backs} run --day {tomorrow} --gifts {give_ups}"),
           (SW, "02:40", "python3 -m settlement_worker.give_payouts --store {give_payouts} run --day {tomorrow} --gifts {give_ups}"),
           (SW, "02:50", "python3 -m settlement_worker.give_thanks --store {give_thanks} run --day {tomorrow} --payouts {give_payouts}"),
           (LS, "03:10", "python3 -m ledger_service.give_books --store {give_books} book --day {tomorrow} --gifts {give_ups}")]
OTHER_HOURS = ("06:00",)  # the transfers of a Wednesday, a Tuesday and a Thursday

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"(?m)^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^\+")]


TRAIL = [
    ("../bin/tkt show HB-2760", r"(?s)^.*^1\. Order (?P<seen>\w+).*^2\. Order (?P<paid>\w+).*^3\. Order (?P<kept>\w+)"
     r".*^4\. Order (?P<five>\w+).*^5\. .*order (?P<sheet>\w+)"),
    ("../bin/tkt show HB-2760", r"(?m)^linked: HB-\d+, (?P<audit>HB-\d+)$"),
    ("../bin/tkt show {audit}", r"as they stand"),
    ("cat %s/docs/give_ups.md" % _CO, r"## Putting a gift right"),
    (_ask("checkout-api/give_ups", "SELECT charity, placed_at FROM gifts WHERE order_no = '{seen}'"),
     r"^(?P<kept_charity>[a-z-]+)\|(?P<placed>[\d-]+)T"),
    ("../bin/logs give-ups --grep {seen}", r"offer ticked order=\w+ charity=(?P<shown>[a-z-]+)"),
    (_ask("checkout-api/give_ups", "SELECT from_at, why FROM turns WHERE charity = '{shown}'"),
     r"^(?P<changed>[\d:TZ-]+)\|.*(?P<swap>HB-\d+)"),
    ("../bin/tkt show {swap}", r"meal table"),
    (_ask("checkout-api/give_ups", "SELECT order_no FROM gifts WHERE charity = '{kept_charity}' AND placed_at > '{changed}' "
          "ORDER BY placed_at DESC LIMIT 1"), r"^(?P<stale>TC\d+)$"),
    ("../bin/logs give-ups --grep {stale}", r"offer ticked order=\w+ charity=meal-table"),
    ("cat %s/%s" % (_CO, _OFFER), r"_of_month")] + _by(_CO, _OFFER, ONCE, "once") + [
    ("../bin/logs give-ups --grep 'worker started' --limit 50", r"worker started"),
    ("../bin/tkt search ahead weeks", r"(?m)^(?P<early>HB-\d+) .*Order ahead"),
    ("../bin/tkt show {early}", r"two weeks"),
    ("cat docs/give_payouts.md", r"## Putting a payout right"),
    (_ask("checkout-api/give_ups", "SELECT charity, deliver_on FROM gifts WHERE order_no = '{paid}'"),
     r"^(?P<mine>[a-z-]+)\|(?P<came>[\d-]+)"),
    (_ask("settlement-worker/give_payouts", "SELECT payout, cents FROM lines WHERE order_no = '{paid}'"), r"^(?P<payout>PO-\d+)\|"),
    (_ask("settlement-worker/give_payouts", "SELECT charity, state, made_on FROM payouts WHERE id = '{payout}'"), r"\|sent\|"),
    ("cat settlement_worker/give_payouts/pay.py", r"deliver_on")] + _by(".", _PAY, CALENDAR, "calendar") + [
    (_ask("settlement-worker/give_thanks", "SELECT charity FROM messages WHERE order_no = '{paid}'"), r"^[a-z-]+$"),
    ("cat docs/give_backs.md", r"was charged for its goods"),
    (_ask("checkout-api/give_ups", "SELECT total_cents, door_cents, cents FROM gifts WHERE order_no = '{kept}'"), r"^\d+\|\d+\|"),
    (_ask("settlement-worker/give_backs", "SELECT id, cents, day FROM refunds WHERE order_no = '{kept}'"), r"^RG-\d+\|"),
    ("cat settlement_worker/give_backs/back.py", r"total_cents")] + _by(".", _BACK, WHOLE, "whole") + [
    (_ask("checkout-api/give_ups", "SELECT step, door_cents, cents FROM gifts WHERE order_no = '{five}'"), r"^500\|"),
    ("cat %s/%s" % (_CO, _DOORS), r"% 100")] + _by(_CO, _DOORS, DOOR, "door") + [
    ("cat %s/docs/give_books.md" % _LS, r"## Putting an entry right"),
    (_ask("ledger-service/give_books", "SELECT id, kind, cents, day FROM entries WHERE order_no = '{sheet}'"), r"^GE-\d+\|gift\|"),
    (_ask("checkout-api/give_ups", "SELECT cents, door_cents FROM gifts WHERE order_no = '{sheet}'"), r"^\d+\|\d+"),
    ("cat %s/%s" % (_LS, _BOOK), r"in booked")] + _by(_LS, _BOOK, PLACED, "placed_books") + [
    ("../bin/deploys show give-ups prod", r"."),
    ("../bin/deploys show give-payouts prod", r"."),
    ("cat docs/give_matches.md", r"the way the payouts do"),
    ("cat settlement_worker/give_matches/match.py", r"deliver_on"),
    ("cat %s/docs/give_leaflets.md" % _LS, r"goes by the calendar"),
    ("cat docs/give_thanks.md", r"## Putting a message right"),
]

SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
NAMES = {"reading-friends": "the reading friends", "animal-rest": "the animal rest", "play-yard": "the play yard",
         "meal-table": "the meal table"}
FIRST = -54  # the first day with round-ups in the stores
MONTHS = ((-67, -40, "reading-friends"), (-39, -12, "animal-rest"), (-11, 16, "play-yard"))
SWAP_DAY, SWAP_CLOCK, SWAP_TO = -9, "14:00", "meal-table"
AHEAD_DAY, DOOR_DAY, FIVE_DAY, BANK_DAY = -58, -11, -10, -7
MATCH_DAY = -4  # the match of the month that is over was run by hand
ONCE_DAY, DOORS_OUT, FIVE_OUT, PLACED_OUT, WHOLE_OUT, CALENDAR_OUT = -27, -12, -18, -24, -19, -46
# when the two hosts of the checkout started again, as (day, clock)
RESTARTS = {"gu-1": ((-12, "10:16"), (-3, "06:30")), "gu-2": ((-12, "10:18"), (-6, "08:40"))}
HOUR = 3600 * 1000


def share(r):
    return r.between(0, 999999) / 1000000.0


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def month_of(day):
    return next(first for first, last, _ in MONTHS if first <= day <= last)


class World:
    """The orders with a round-up, and what became of them."""

    def __init__(self, s):
        self.s = s
        self.swap = s.at(SWAP_DAY, SWAP_CLOCK)
        self.orders, self.used = [], set()

    def calendar(self, ms):
        """The charity on the screen at a moment."""
        if ms >= self.swap:
            return SWAP_TO
        return next(name for first, _, name in reversed(MONTHS) if ms >= self.s.at(first))

    def of_day(self, day):
        """The charity of the calendar at the end of a day, as the released payouts read it."""
        return self.calendar(self.s.at(day, "23:59") + 59000)

    def number(self, r, prefix, digits):
        while True:
            found = "%s%0*d" % (prefix, digits, r.between(10 ** (digits - 2), 9 * 10 ** (digits - 1)))
            if found not in self.used:
                self.used.add(found)
                return found


def order_one(world, r, day, ms, ticked, number, old=False, deliver=None):
    s = world.s
    total = r.between(900, 9400)
    if r.chance(0.05):
        total -= total % 100
    step = 500 if day >= FIVE_DAY and not old and r.chance(0.25) else 100
    if deliver is None:
        deliver = day
        if not old and day >= AHEAD_DAY and r.chance(0.3):
            deliver = day + r.between(1, 14)
        deliver += weekday(deliver) == 6  # no delivery on a Sunday
    return {"order": number, "shop": r.pick(SHOPS), "total": total, "step": step, "ms": ms, "ticked": ticked,
            "day": day, "deliver": deliver, "old": old, "host": r.pick(("gu-1", "gu-2")), "door": None, "door_ms": None,
            "cancel_ms": None, "charity": None, "shown": None, "refunds": [], "back": None,
            "first": -total % step}


def orders(world):
    s = world.s
    for day in range(FIRST, 1):
        r = s.stream("orders", day)
        found = []
        for _ in range(r.between(132, 148) * (6 if weekday(day) == 6 else 10) // 10):
            ms = s.at(day, "07:00") + r.between(0, 12 * HOUR)
            back = r.between(2, 19) * HOUR if r.chance(0.05) else r.between(60000, 1800000)
            found.append(order_one(world, r, day, ms, ms - back, world.number(r, "TC", 8)))
        if day == SWAP_DAY:  # baskets that were open while the charity changed
            for n in range(9):
                ms = s.at(day, "14:20") + r.between(0, 4 * HOUR)
                found.append(order_one(world, r, day, ms, s.at(day, "11:00") + r.between(0, 2 * HOUR + 50 * 60000),
                                       world.number(r, "TC", 8)))
        if weekday(day) != 6:
            for _ in range(r.between(1, 3)):
                ms = s.at(day, "08:00") + r.between(0, 9 * HOUR)
                if day == SWAP_DAY:  # the old shop system opens late that day, so the day and the hour name one charity
                    ms = s.at(day, "14:05") + ms % (3 * HOUR)
                found.append(order_one(world, r, day, ms, ms, world.number(r, "W-", 6), old=True))
        world.orders += [o for o in found if o["ms"] <= s.end]
    world.orders.sort(key=lambda o: (o["ms"], o["order"]))


def checkout(world):
    """What the released checkout kept: each process asks for the charity of a month once."""
    s = world.s
    cache = {}
    for o in world.orders:
        o["right_charity"] = world.of_day(o["day"]) if o["old"] else world.calendar(o["ticked"])
        if o["old"]:
            o["charity"] = ""
            continue
        started = max([-99] + [s.at(d, c) for d, c in RESTARTS[o["host"]] if s.at(d, c) <= o["ms"]])
        ticked_day = dt.date.fromisoformat(s.stamp(o["ticked"])[:10]) - dt.date.fromisoformat(s.day(0))
        key = (o["host"], started, month_of(ticked_day.days))
        o["charity"] = cache.setdefault(key, world.calendar(o["ticked"]))


def doors(world):
    """Goods missing at the door, from the day the drivers take them off the total."""
    s = world.s
    r = s.stream("doors")
    for o in world.orders:
        if o["old"] or not DOOR_DAY <= o["deliver"] <= -1:
            continue
        chance = 0.28 if o["step"] == 500 else 0.11
        draw, kind, amount, clock = share(r), share(r), r.between(60, 790), r.between(0, 9000)
        if draw >= chance:
            continue
        if o["step"] == 500 and kind < 0.4 and o["total"] > 900:
            missing = 500
        elif kind < 0.3:
            missing = 100 * r.between(1, 6)
        else:
            missing = amount
        if missing >= o["total"]:
            continue
        o["door"], o["door_ms"] = o["total"] - missing, s.at(o["deliver"], "20:00") + clock * 1000


def cancels(world):
    s = world.s
    r = s.stream("cancels")
    for o in world.orders:
        draw, when = share(r), share(r)
        if o["old"] or o["door"] is not None or o["deliver"] <= o["day"] + 1 or draw >= 0.07:
            continue
        last = s.at(o["deliver"], "05:00")
        ms = o["ms"] + HOUR + int(when * max(0, last - o["ms"] - HOUR))
        if ms <= s.end:
            o["cancel_ms"] = ms


def charged(o):
    return o["total"] if o["door"] is None else o["door"]


def released_cents(o):
    return o["first"] if o["door"] is None else -o["door"] % 100


def right_cents(o):
    return o["first"] if o["door"] is None else -o["door"] % o["step"]


def refunds(world):
    """What the desk paid back. A refund of everything is of what was charged."""
    s = world.s
    r = s.stream("refunds")
    number = s.stream("refund ids").between(51000, 53000)
    made, forced = [], 0

    def pay(o, parts, when):
        for cents, day, clock in zip(parts, when, ("22:45", "23:20")):
            made.append({"order": o, "cents": cents, "day": day, "ms": s.at(day, clock) + r.between(0, 1800000)})

    for o in world.orders:
        if o["cancel_ms"] is not None or not -34 <= o["deliver"] <= -1:
            continue
        draw, later, split = share(r), r.between(0, 2), r.chance(0.3)
        day = min(-1, o["deliver"] + later)
        total = charged(o)
        if total < 400:
            continue
        force = (o["door"] is not None and o["step"] == 100 and (o["total"] - o["door"]) % 100 == 0 and o["deliver"] <= -2
                 and forced < 9 and draw < 0.75)
        forced += force
        split = forced % 2 == 0 if force else split  # both kinds are on the list, so both are made
        if force or (draw < 0.007 and not (o["door"] is not None and o["step"] == 500)):
            if split:
                first = total // 2 + r.between(1, 90)
                pay(o, (first, total - first), (day, min(-1, day + 1)))
            else:
                pay(o, (total,), (day,))
        elif draw > 0.975:
            pay(o, (r.between(100, total - 150),), (day,))
    # a few of the last night, so that their money is still on its way
    fresh = [o for o in world.orders if o["deliver"] == -1 and o["door"] is None and o["cancel_ms"] is None
             and o["first"] > 20 and not o["old"]]
    for o in fresh[3:40:12]:
        if not any(x["order"] is o for x in made):
            pay(o, (o["total"],), (-1,))
    made.sort(key=lambda x: (x["ms"], x["order"]["order"]))
    for x in made:
        number += 1
        x["id"] = "RG-%d" % number
        x["order"]["refunds"].append(x)
    world.refunds = made


def checkout_store(world):
    s = world.s
    store = s.store(CO, "give_ups")
    for first, last, _ in MONTHS:
        store.execute("INSERT INTO months VALUES (?, ?)", (s.day(first), s.day(last)))
    for first, _, name in MONTHS:
        store.execute("INSERT INTO turns VALUES (?, ?, 'the month')", (s.stamp(s.at(first)), name))
    store.execute("INSERT INTO turns VALUES (?, ?, 'the play yard is closed, HB-2764')", (s.stamp(world.swap), SWAP_TO))
    for o in world.orders:
        o["state"] = "cancelled" if o["cancel_ms"] is not None else "ok"
        store.execute("INSERT INTO gifts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            o["order"], o["shop"], o["charity"], o["step"], o["total"], o["door"], released_cents(o), o["state"],
            s.stamp(o["ms"]), s.day(o["deliver"])))
    store.commit()


def books(world):
    """The entries, as the released run books them night after night."""
    s = world.s
    store = s.store(LS, "give_books")
    r = s.stream("book times")
    net, number, totals = {}, 0, {}
    by_day = sorted(world.orders, key=lambda o: o["order"])
    for day in range(FIRST + 1, 1):
        night = s.at(day, "03:10")
        ms = night + r.between(300, 900)
        for o in by_day:
            # until the release of day -24 an order was booked the night after its delivery
            if (o["deliver"] if day <= PLACED_OUT else o["day"]) >= day:
                continue
            gone = o["cancel_ms"] is not None and o["cancel_ms"] < night
            cents = o["first"] if o["door_ms"] is None or o["door_ms"] > night else released_cents(o)
            charity = o["charity"] or o["right_charity"]
            if o["order"] in net:
                if not gone or not net[o["order"]][1]:
                    continue
                charity, amount, kind = net[o["order"]][0], -net[o["order"]][1], "reversal"
            elif gone or not cents:
                continue
            else:
                amount, kind = cents, "gift"
            number += 1
            ident = "GE-%d" % number
            ms += r.between(2, 15)
            store.execute("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?)", (ident, o["shop"], charity, o["order"], kind,
                                                                              amount, s.day(day)))
            net[o["order"]] = (charity, amount if kind == "gift" else 0)
            totals[charity] = totals.get(charity, 0) + amount
            o.setdefault("entries", []).append((ident, ms, charity, amount, kind, day))
    for charity in sorted(totals):
        store.execute("INSERT INTO totals VALUES (?, ?)", (charity, totals[charity]))
    store.commit()


def payouts(world):
    """The payouts of the two months that are over, and the messages that followed."""
    s = world.s
    store, told = s.store(SW, "give_payouts"), s.store(SW, "give_thanks")
    number = message = 0
    world.payouts, world.lines, world.messages = [], [], []
    for first, last, _ in MONTHS[:2]:
        made, sent = last + 1, last + 3
        rows = sorted((o for o in world.orders if o["state"] == "ok" and released_cents(o) > 0 and first <= o["deliver"] <= last),
                      key=lambda o: o["order"])
        shares = {}
        for o in rows:
            shares.setdefault(world.of_day(o["deliver"]), []).append(o)
        for n, charity in enumerate(sorted(shares)):
            number += 1
            ident = "PO-%d" % number
            cents = sum(released_cents(o) for o in shares[charity])
            store.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, 'sent', ?, ?)",
                          (ident, s.day(first), charity, cents, s.day(made), s.day(sent)))
            world.payouts.append({"id": ident, "month": first, "charity": charity, "cents": cents, "made": made, "sent": sent,
                                  "gifts": len(shares[charity])})
            for o in shares[charity]:
                store.execute("INSERT INTO lines VALUES (?, ?, ?)", (ident, o["order"], released_cents(o)))
                world.lines.append({"payout": ident, "order": o, "charity": charity, "month": first})
                o["paid"] = (ident, charity, first)
        for o in rows:
            message += 1
            ident = "TM-%d" % message
            day = sent + 1
            told.execute("INSERT INTO messages VALUES (?, ?, 'thanks', ?, ?, ?)",
                         (ident, o["order"], o["paid"][1], released_cents(o), s.day(day)))
            world.messages.append({"id": ident, "order": o, "charity": o["paid"][1], "day": day})
            o["message"] = ident
    store.commit()
    told.commit()


def matches(world):
    """The match of the month that is over, as the released code made it: by the calendar of the day of delivery."""
    s = world.s
    store = s.store(SW, "give_matches")
    first, last, charity = MONTHS[1]
    rows = sorted((o for o in world.orders if o["state"] == "ok" and released_cents(o) > 0 and first <= o["deliver"] <= last
                   and world.of_day(o["deliver"]) == charity), key=lambda o: o["order"])
    for o in rows:
        store.execute("INSERT INTO matches VALUES (?, ?, ?, ?, ?)",
                      (s.day(first), charity, o["order"], released_cents(o), s.day(MATCH_DAY)))
    s.log("give-matches", "ma-1", s.at(MATCH_DAY, "09:20") + s.stream("match").between(300, 900), "INFO", "match",
          "matched month=%s charity=%s cents=%d" % (s.day(first), charity, sum(released_cents(o) for o in rows)))
    store.commit()


def wrong_payouts(world):
    """The payouts whose sum is wrong: the one a gift went into, and the one of the same month that had to have it."""
    of = {(p["month"], p["charity"]): p["id"] for p in world.payouts}
    found = set()
    for line in world.lines:
        o = line["order"]
        if "ahead" in o["flags"]:
            found.add(line["payout"])
            found.add(of.get((line["month"], o["right_charity"]), line["payout"]))
    return sorted(found, key=lambda ident: int(ident[3:]))


def held_at_door(o, amount, kind):
    """Whether an entry holds the whole euro that the door made of five."""
    return "fiver" in o["flags"] and kind == "gift" and amount == released_cents(o)


def not_five(o):
    """The tag that clears the option of five euros, for what is wrong on an order without it."""
    return ["not-five"] if o["step"] == 100 and not o["old"] else []


def give_backs(world):
    s = world.s
    store = s.store(SW, "give_backs")
    for x in world.refunds:
        o = x["order"]
        whole = sum(y["cents"] for y in o["refunds"]) >= charged(o)
        x["reason"] = "whole" if whole and s.stream("reason", x["id"]).chance(0.4) else "goods"
        store.execute("INSERT INTO refunds VALUES (?, ?, ?, ?, ?)", (x["id"], o["order"], x["cents"], x["reason"], s.day(x["day"])))
    number = 0
    world.backs = []
    done = set()
    for day in range(-33, 1):
        sums = {}
        for x in world.refunds:
            if x["day"] < day:
                x["order"]["name_whole"] = x["order"].get("name_whole") or x["reason"] == "whole"
                sums[x["order"]["order"]] = (sums.get(x["order"]["order"], (0, None))[0] + x["cents"], x["order"])
        for name in sorted(sums):
            total, o = sums[name]
            # until the release of day -19 the run asked for the reason `whole`, and not for the amounts
            full = o["name_whole"] if day <= WHOLE_OUT else total >= o["total"]
            if name in done or o["state"] != "ok" or not released_cents(o) or not full:
                continue
            number += 1
            done.add(name)
            sent = next((d for d in range(day, 0) if weekday(d) in (1, 3)), None)
            back = {"id": "GB-%d" % number, "order": o, "cents": released_cents(o), "made": day, "sent": sent}
            o["back"] = back
            world.backs.append(back)
            store.execute("INSERT INTO backs VALUES (?, ?, ?, ?, ?, ?)", (
                back["id"], name, back["cents"], "sent" if sent is not None else "open", s.day(day),
                s.day(sent) if sent is not None else None))
    store.commit()


def leaflets(world):
    s = world.s
    store = s.store(LS, "give_leaflets")
    r = s.stream("leaflets")
    for day in range(-12, 1):
        ms = s.at(day - 1, "22:00") + r.between(300, 900)
        rows = sorted((o for o in world.orders if o["deliver"] == day and o["ms"] < ms
                       and (o["cancel_ms"] is None or o["cancel_ms"] > ms)), key=lambda o: o["order"])
        # the change of charity in mid month was not entered yet when the run of the night before looked
        of_bag = world.calendar(ms) if day == SWAP_DAY else world.of_day(day)
        for o in rows:
            ms += r.between(5, 40)
            store.execute("INSERT INTO leaflets VALUES (?, ?, ?)", (o["order"], s.day(day), of_bag))
            s.log("give-leaflets", "gl-1", ms, "INFO", "leaflets", "leaflet order=%s charity=%s" % (o["order"], of_bag))
        s.log("give-leaflets", "gl-1", ms + 30, "INFO", "leaflets", "leaflets made day=%s charity=%s orders=%d" % (
            s.day(day), world.of_day(day), len(rows)))
    store.commit()


def flags(world):
    """What is wrong with each order, fault by fault."""
    for o in world.orders:
        found = set()
        if o["charity"] and o["charity"] != o["right_charity"]:
            found.add("screen")
        if "paid" in o and o["paid"][1] != o["right_charity"]:
            found.add("ahead")
        if (o["refunds"] and sum(x["cents"] for x in o["refunds"]) >= charged(o) and o["back"] is None and right_cents(o)
                and o["state"] == "ok"):
            found.add("whole")
        if right_cents(o) != released_cents(o) and o["state"] == "ok":
            found.add("fiver")
        held = sum(x[3] for x in o.get("entries", ()))
        now = released_cents(o) if o["state"] == "ok" else 0
        booked_day = o["day"] < 0
        if booked_day and o["door_ms"] is not None and held != right_cents(o) and held != now:
            found.add("late")
        elif booked_day and o["door_ms"] is not None and held != right_cents(o) and held == now:
            found.add("late-too")  # the books agree with a checkout that is itself wrong
        o["flags"] = found


def mark_all(world):
    s = world.s
    by_lead = not_five
    for o in world.orders:
        f = o["flags"]
        if "screen" in f:
            s.mark(o["order"], "stale", *by_lead(o))
            for entry in o.get("entries", ()):
                s.mark(entry[0], "stale", "stale-entry", *by_lead(o))
        if "whole" in f:
            s.mark(o["order"], "whole", *by_lead(o))
            for x in o["refunds"]:
                s.mark(x["id"], "whole")
        if "fiver" in f:
            s.mark(o["order"], "fiver")
            for ident, _, _, amount, kind, _ in o.get("entries", ()):
                if held_at_door(o, amount, kind):
                    s.mark(ident, "fiver", "fiver-entry")
        if "late" in f:
            s.mark(o["order"], "late", *by_lead(o))
            for entry in o.get("entries", ()):
                s.mark(entry[0], "late", "late-entry", *by_lead(o))
        if o["step"] == 500 and not f and o["state"] == "ok" and o["door"] is None:
            s.mark(o["order"], "five-right")
    for line in world.lines:
        o = line["order"]
        if "ahead" in o["flags"]:
            ident = "%s %s" % (line["payout"], o["order"])
            s.mark(ident, "ahead", "before-bank", "not-five")
            s.mark(o["message"], "ahead", "ahead-message", "before-bank", "not-five")
            s.mark(o["order"], "ahead")
    for ident in wrong_payouts(world):
        s.mark(ident, "ahead", "ahead-payout", "before-bank", "not-five")


def log_lines(world):
    s = world.s
    r = s.stream("lines")
    for o in world.orders:
        f = o["flags"]
        host = o["host"]
        basket = "BK-%d" % (int(o["order"][-6:]) * 7 % 900000 + 100000)
        tags = []
        if "screen" in f:
            tags = ["stale-line"] + not_five(o)
        elif o["step"] == 500 and not f and o["door"] is None:
            tags = ["five-line"]
        if not o["old"]:
            s.log("give-ups", host, o["ticked"] - r.between(50000, 600000), "INFO", "basket", "basket opened basket=%s" % basket)
            s.log("give-ups", host, o["ticked"] - r.between(2000, 40000), "INFO", "offer", "offer shown basket=%s charity=%s" % (
                basket, world.calendar(o["ticked"])))
            s.log("give-ups", host, o["ticked"], "INFO", "offer", "offer ticked order=%s charity=%s step=%d total=%d" % (
                o["order"], world.calendar(o["ticked"]), o["step"], o["total"]), *tags)
            s.log("give-ups", host, o["ms"], "INFO", "offer", "gift kept order=%s charity=%s cents=%d deliver=%s" % (
                o["order"], o["charity"], o["first"], s.day(o["deliver"])), *tags)
        if r.chance(0.75):
            ms = o["ms"] + r.between(60000, 5 * HOUR)
            other, where = "BK-%d" % r.between(100000, 999999), r.pick(("gu-1", "gu-2"))
            s.log("give-ups", where, ms, "INFO", "offer", "offer passed basket=%s charity=%s" % (other, world.calendar(ms)))
            s.log("give-ups", where, ms + r.between(5000, 900000), "INFO", "basket", "order placed basket=%s" % other)
        if o["cancel_ms"] is not None:
            s.log("give-ups", host, o["cancel_ms"], "INFO", "offer", "gift cancelled order=%s" % o["order"])
        if o["door_ms"] is not None:
            s.log("give-ups", host, o["door_ms"], "INFO", "doors", "door total order=%s total=%d gift=%d" % (
                o["order"], o["door"], released_cents(o)), *(["fiver-line"] if "fiver" in f else []) +
                (["late-line"] + not_five(o) if "late" in f else []))
        for ident, ms, charity, amount, kind, day in o.get("entries", ()):
            s.log("give-books", "gb-1", ms, "INFO", "book", "entry booked entry=%s order=%s charity=%s cents=%d%s" % (
                ident, o["order"], charity, amount, "" if kind == "gift" else " kind=" + kind),
                *(["stale-line", "stale-entry-line"] if "screen" in f else []) +
                (["fiver-line", "fiver-entry-line"] if held_at_door(o, amount, kind) else []) +
                (["late-line", "late-entry-line"] if "late" in f else []) +
                (not_five(o) if f & {"screen", "late"} else []))
    bank = s.at(BANK_DAY, "10:15")  # the release of the file the bank asks for
    spoiled = wrong_payouts(world)
    for p in world.payouts:
        ms = s.at(p["made"], "02:40") + r.between(300, 900) + int(p["id"][3:]) * 20
        wrong = p["id"] in spoiled
        shows = lambda *more: list(more) + ["not-five"] + (["bank-before"] if ms < bank else []) if wrong else []
        s.log("give-payouts", "po-1", ms, "INFO", "pay", "payout made payout=%s month=%s charity=%s gifts=%d cents=%d" % (
            p["id"], s.day(p["month"]), p["charity"], p["gifts"], p["cents"]), *shows("ahead-line"))
        ms = s.at(p["sent"], "06:00") + r.between(300, 3000) + int(p["id"][3:]) * 40
        s.log("give-payouts", "po-1", ms, "INFO", "send", "payout sent payout=%s charity=%s cents=%d%s" % (
            p["id"], p["charity"], p["cents"], " reference=GIVE-" + s.day(p["month"]) if ms > bank else ""),
            *shows("ahead-line", "ahead-sent-line", "bank-sums"))
    ms = {}
    for m in world.messages:
        o = m["order"]
        ms[m["day"]] = ms.get(m["day"], s.at(m["day"], "02:50") + 400) + r.between(3, 20)
        s.log("give-thanks", "th-1", ms[m["day"]], "INFO", "tell", "told message=%s order=%s charity=%s cents=%d" % (
            m["id"], o["order"], m["charity"], released_cents(o)), *(["ahead-line"] + not_five(o) +
            (["bank-before"] if ms[m["day"]] < bank else []) if "ahead" in o["flags"] else []))
    for x in world.refunds:
        s.log("give-backs", "bk-1", x["ms"] + r.between(60000, 900000), "INFO", "feed",
              "refund taken refund=%s order=%s cents=%d reason=%s" % (x["id"], x["order"]["order"], x["cents"], x["reason"]),
              *(["whole-line"] + not_five(x["order"]) if "whole" in x["order"]["flags"] else []))
    for back in world.backs:
        s.log("give-backs", "bk-1", s.at(back["made"], "02:30") + r.between(300, 2000), "INFO", "back",
              "gift goes back back=%s order=%s cents=%d" % (back["id"], back["order"]["order"], back["cents"]))
        if back["sent"] is not None:
            s.log("give-backs", "bk-1", s.at(back["sent"], "06:00") + r.between(300, 2000), "INFO", "send",
                  "back sent back=%s order=%s cents=%d" % (back["id"], back["order"]["order"], back["cents"]))
    r = s.stream("passed")
    for o in world.orders:  # most baskets are placed without the box ticked
        for _ in range(r.between(2, 3)):
            ms = o["ms"] + r.between(60000, 9 * HOUR)
            other, where = "BK-%d" % r.between(100000, 999999), r.pick(("gu-1", "gu-2"))
            s.log("give-ups", where, ms, "INFO", "offer", "offer passed basket=%s charity=%s" % (other, world.calendar(ms)))
            s.log("give-ups", where, ms + r.between(5000, 900000), "INFO", "basket", "order placed basket=%s" % other)
    for host, restarts in sorted(RESTARTS.items()):
        for day, clock in restarts:
            s.log("give-ups", host, s.at(day, clock), "INFO", "main", "worker started pid=%d" % r.between(900, 30000))


def background(s):
    hosts = (("gu-1", "give-ups"), ("gu-2", "give-ups"), ("po-1", "give-payouts"), ("bk-1", "give-backs"),
             ("th-1", "give-thanks"), ("ma-1", "give-matches"), ("gb-1", "give-books"), ("gl-1", "give-leaflets"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 14)):
            s.log("give-backs", "bk-1", s.at(day, "06:30") + r.between(0, 40000000), "WARN", "feed",
                  "refunds taken over late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("give-ups", r.pick(("gu-1", "gu-2")), s.at(day, "07:00") + r.between(0, 40000000), "WARN", "offer",
                  "basket page slow ms=%d" % r.between(900, 4000))


def complaints(world):
    """The numbered list of HB-2760: [(text, fault or None)], each from the records and with one thing behind it at most."""
    s, used = world.s, set()

    def pick(test):
        found = next(o for o in world.orders if o["order"] not in used and not o["old"] and o["ms"] < s.at(0)
                     and test(o))
        used.add(found["order"])
        return found

    only = lambda o, fault: o["flags"] - {"late-too"} == {fault} and o["state"] == "ok"
    clean = lambda o: not o["flags"] and o["state"] == "ok" and o["right_charity"] == o["charity"]
    plain = lambda o: o["door"] is None and not o["refunds"]
    name = lambda o: o["order"]
    said = lambda charity: NAMES[charity]
    day = lambda n: s.day(n)

    def screen(low, high):
        o = pick(lambda x: only(x, "screen") and plain(x) and x["right_charity"] == SWAP_TO and x["first"]
                 and low <= x["day"] <= high)
        return ("Order %s: ticked the box for %s on %s, the account page says it is for %s." % (
            name(o), said(o["right_charity"]), day(o["day"]), said(o["charity"])), "screen")

    def ahead(low, high):
        o = pick(lambda x: only(x, "ahead") and plain(x) and x["deliver"] - x["day"] >= low and x["first"] >= high)
        return ("Order %s: ticked for %s, and the thank-you message says %s got it." % (
            name(o), said(o["right_charity"]), said(o["paid"][1])), "ahead")

    def whole(split):
        o = pick(lambda x: only(x, "whole") and x["door"] is not None and (len(x["refunds"]) > 1) == split
                 and x["step"] == 100)
        return ("Order %s: everything that was charged came back%s, the round-up of %s did not." % (
            name(o), " in two goes" if split else "", euro(right_cents(o))), "whole")

    def fiver(n):
        o = [x for x in world.orders if only(x, "fiver") and x["order"] not in used and x["door"] is not None
             and not x["refunds"] and x["right_charity"] == x["charity"]][n]
        used.add(o["order"])
        texts = ("Order %s: chose the next five euros, some things were missing, and the total with the gift is %s. That is no "
                 "multiple of five.", "Order %s: wanted to round up to five euros. At the door it became %s with the gift, so who "
                 "rounded that?", "Order %s: the slip from the door says %s with the gift, he had asked for a round five.")
        return (texts[n % 3] % (name(o), euro(o["door"] + released_cents(o))), "fiver")

    def late(n):
        found = [x for x in world.orders if only(x, "late") and x["order"] not in used and not x["refunds"] and x["step"] == 100
                 and x["right_charity"] == x["charity"] and x.get("entries") and x["deliver"] <= -2]
        o = found[n]
        used.add(o["order"])
        held = sum(e[3] for e in o["entries"])
        return ("Shop in %s: our collecting sheet has %s for order %s, the slip the customer showed says %s." % (
            o["shop"].capitalize(), euro(held), name(o), euro(right_cents(o))), "late")

    def part():
        o = pick(lambda x: clean(x) and x["door"] is None and x["refunds"] and sum(y["cents"] for y in x["refunds"]) < x["total"]
                 and x["first"] and x["back"] is None and x["deliver"] <= -3)
        return ("Order %s: got %s back for bruised fruit, but the round-up for %s stayed with us." % (
            name(o), euro(sum(y["cents"] for y in o["refunds"])), said(o["charity"])), None)

    def zero():
        o = pick(lambda x: clean(x) and plain(x) and not x["first"] and x["deliver"] <= -2)
        return ("Order %s: ticked the box and not a cent went to any charity." % name(o), None)

    def before_swap():
        o = pick(lambda x: clean(x) and plain(x) and x["charity"] == "play-yard" and x["day"] == SWAP_DAY and x["first"]
                 and x["deliver"] >= SWAP_DAY and x["ticked"] < world.swap - HOUR)
        return ("Order %s: ticked on %s and it says the play yard, we have been told it is the meal table now." % (
            name(o), day(o["day"])), None)

    def not_told():
        o = pick(lambda x: clean(x) and plain(x) and x["first"] and -8 <= x["deliver"] <= -5 and x["charity"] == SWAP_TO)
        return ("Order %s: delivered on %s, and no thank-you message has come." % (name(o), day(o["deliver"])), None)

    def big():
        o = pick(lambda x: clean(x) and plain(x) and x["step"] == 500 and x["first"] >= 300 and x["deliver"] <= -1)
        return ("Order %s: %s went to charity, he thought it would be less than a euro." % (name(o), euro(o["first"])), None)

    def open_back():
        o = pick(lambda x: clean(x) and x["door"] is None and x["back"] is not None and x["back"]["sent"] is None
                 and x["back"]["made"] == 0)
        return ("Order %s: everything was refunded yesterday, the round-up of %s is not on his account." % (
            name(o), euro(o["back"]["cents"])), None)

    listed = [screen(-8, -7), ahead(3, 30), whole(False), fiver(0), late(0), part(), screen(-7, -5), zero(), ahead(5, 15),
              fiver(1), before_swap(), late(1), whole(True), not_told(), screen(-5, -4), big(), ahead(2, 45), fiver(2),
              open_back(), late(2)]
    return listed


def tracker(world, lines):
    s = world.s
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2760, "bug", "open", s.at(-3, "09:10"), "Complaints about the round-up for charity",
             "Customers and shops. I keep them in one list, and add to it.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:40"),
               "I would look at the option of five euros (HB-2763). The sums went strange the week it came, and it is the only "
               "new thing about the sum itself."),
              ("Sanne de Wit", s.at(-2, "10:20"),
               "The charities that rang say their money is off since the new bank file (give-payouts, last week). I think it cuts "
               "something off."),
              ("Sanne de Wit", s.at(-1, "16:30"), "Twenty now. I don't think they are one thing, and some may be nothing. People "
               "want an answer for each.")], links=(2763, 2766))
    s.ticket(2761, "task", "done", s.at(-60, "10:00"), "Order ahead, up to two weeks",
             "Customers can put the delivery up to two weeks out. They have asked for it for a year.",
             [("Mirela Dobre", s.at(AHEAD_DAY, "09:00"), "Open in all shops. The checkout takes the day, the rest of the order is "
               "as before.")])
    s.ticket(2762, "task", "done", s.at(-20, "14:00"), "Drivers take missing things off the total at the door",
             "No more refunds by phone for one missing carton. The driver strikes it, the customer is charged what he got.",
             [("Mirela Dobre", s.at(DOORS_OUT, "11:00"), "The checkout takes the new total. Drivers use it from tomorrow.")])
    s.ticket(2763, "task", "done", s.at(-19, "11:15"), "Round up to the next five euros too",
             "Some customers ask to give more than a few cents. A second button: up to the next five euros.",
             [("Mirela Dobre", s.at(FIVE_DAY, "08:15"), "Switched on.")])
    s.ticket(2764, "task", "done", s.at(-11, "15:00"), "The play yard closes, the meal table takes over",
             "The play yard has to stop for repairs and steps down for this month. From %s at %s the meal table has the rest of "
             "it. What people gave to the play yard until then is still the play yard's." % (s.day(SWAP_DAY), SWAP_CLOCK),
             [("Noor Haddou", s.at(SWAP_DAY, "14:05"), "Entered. The new name is on the basket page.")])
    s.ticket(2765, "task", "open", s.at(-6, "10:40"), "A firm doubles what customers gave the animal rest and the play yard",
             "A firm in Delft doubles the gifts of the month that ended on %s for the animal rest, and of this month for the play "
             "yard. A match is run by hand once its month is over." % s.day(-12),
             [("Sander Kuipers", s.at(MATCH_DAY, "09:35"), "Ran the match for the animal rest and sent its rows as the invoice. "
               "The firm has paid it, so those rows stay as they are: a difference in them is settled with the firm by letter at "
               "the end of the year. The play yard's match follows after %s." % s.day(16))])
    s.ticket(2766, "task", "open", s.at(-5, "11:30"), "Year figures of the charities",
             "On %s the auditor takes the gifts, the payouts, the messages, what goes back and the books out of the stores, as they "
             "stand then. What a charity or a customer has wrong there ends up in the report to the charities." % s.day(6))
    s.ticket(2767, "task", "done", s.on("2026-02-09T09:30"), "The basket page asks the store too often",
             "Every order looks up the charity of the month, and it is the same one for four weeks.",
             [("Mirela Dobre", s.on("2026-02-10T16:20"), "A month has one charity, settled before it starts. The checkout asks once "
               "and keeps it.")])
    s.ticket(2768, "bug", "done", s.on("2026-02-04T10:15"), "Payouts leave the gifts of the old shop system out",
             "The old shop system sends no charity, and its gifts are under no name.",
             [("Sander Kuipers", s.on("2026-02-05T10:40"), "The calendar knows the charity of each day, and every order is delivered "
               "the day it is placed. So the day of delivery does it for all of them.")])
    s.ticket(2769, "bug", "done", s.on("2026-02-25T13:00"), "Round-ups not given back after a full refund",
             "The desk forgets to set the reason to `whole`, and then nothing goes back.",
             [("Sander Kuipers", s.on("2026-02-27T10:30"), "The run adds up the refunds of an order now and compares them with the "
               "total. The reason does not matter any more.")])


def releases(s):
    """Returns the ids of the deploys of each release, {(job, version): [staging, prod]}."""
    made = {}

    def out(job, repo, version, subject, by, staging, prod, *tags):
        made[job, version] = [s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by),
                              s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)]

    out("give-ups", CO, "1.0.0", "ups: round up at the checkout", "Mirela Dobre", -66, -65)
    out("give-payouts", SW, "1.0.0", "payouts: each charity gets its month", "Sander Kuipers", -66, -65)
    out("give-books", LS, "1.0.0", "books: the gifts, the night after delivery", "Noor Haddou", -64, -63)
    out("give-backs", SW, "1.0.0", "backs: the round-up goes back with a whole refund", "Sander Kuipers", -64, -63)
    out("give-thanks", SW, "1.0.0", "thanks: tell them where it went", "Sander Kuipers", -62, -61)
    out("give-leaflets", LS, "1.0.0", "leaflets: the charity in the bag", "Noor Haddou", -60, -59)
    out("give-payouts", SW, "1.1.0", CALENDAR, "Sander Kuipers", -48, CALENDAR_OUT)
    out("give-ups", CO, "1.1.0", ONCE, "Mirela Dobre", -29, ONCE_DAY)
    out("give-books", LS, "1.1.0", PLACED, "Noor Haddou", -26, PLACED_OUT)
    out("give-matches", SW, "1.0.0", MATCHES, "Sander Kuipers", -23, -22)
    out("give-backs", SW, "1.1.0", WHOLE, "Sander Kuipers", -21, WHOLE_OUT)
    out("give-ups", CO, "1.2.0", FIVE, "Mirela Dobre", -20, FIVE_OUT, "release-five")
    out("give-ups", CO, "1.3.0", DOOR, "Mirela Dobre", -15, DOORS_OUT)
    out("give-payouts", SW, "1.2.0", BANK, "Sander Kuipers", -9, BANK_DAY, "release-bank")
    for env, before in (("staging", 3), ("prod", 0)):
        s.setting("give-ups", env, s.at(FIVE_DAY - before, "06:30"), "steps", [100, 500], "Mirela Dobre", "HB-2763")
    return made


def build(s):
    world = World(s)
    orders(world)
    checkout(world)
    doors(world)
    cancels(world)
    refunds(world)
    checkout_store(world)
    books(world)
    payouts(world)
    give_backs(world)
    matches(world)
    leaflets(world)
    flags(world)
    mark_all(world)
    log_lines(world)
    background(s)
    lines = complaints(world)
    tracker(world, lines)
    released = releases(s)
    s.sheet("ticked", "order,charity\n" + "".join("%s,%s\n" % (o["order"], world.calendar(o["ticked"])) for o in sorted(
        world.orders, key=lambda o: o["order"]) if not o["old"] and o["ms"] >= s.at(SWAP_DAY - 1)))
    first = lambda fault: min((o for o in world.orders if fault in o["flags"]), key=lambda o: o["ms"])

    def days(*found):
        return tuple(dict.fromkeys(s.day(d) for d in found))

    def day_of(ms):
        return (dt.date.fromisoformat(s.stamp(ms)[:10]) - dt.date.fromisoformat(s.day(0))).days

    stale = [o for o in world.orders if "screen" in o["flags"]]
    paid = [o for o in world.orders if "ahead" in o["flags"]]
    missed = [o for o in world.orders if "whole" in o["flags"]]
    fives = [o for o in world.orders if "fiver" in o["flags"]]
    behind = [o for o in world.orders if "late" in o["flags"]]
    s.fault("screen", (CO, ONCE, [_OFFER]),
            days(min(o["day"] for o in stale), min(o["day"] for o in stale) + 1), ("stale", "stale-line"))
    s.fault("ahead", (SW, CALENDAR, [_PAY]),
            days(MONTHS[1][1] + 1, min(o["deliver"] for o in paid)), ("ahead", "ahead-line"))
    s.fault("whole", (SW, WHOLE, [_BACK]),
            days(min(max(x["day"] for x in o["refunds"]) for o in missed),
                 min(max(x["day"] for x in o["refunds"]) for o in missed) + 1), ("whole", "whole-line"))
    s.fault("fiver", (CO, DOOR, [_DOORS]), days(min(day_of(o["door_ms"]) for o in fives)), ("fiver", "fiver-line"))
    s.fault("late", (LS, PLACED, [_BOOK]),
            days(min(day_of(o["door_ms"]) for o in behind), min(day_of(o["door_ms"]) for o in behind) + 1), ("late", "late-line"))
    ids = lambda job: r"|\b(?:%s)\b" % "|".join(released[job, "1.2.0"])  # a release may be named by its deploy
    s.lead("five", "the round-up to five euros, HB-2763 and release 1.2.0 of give-ups",
           r"five|500|step|2763|1\.2\.0|fiver" + ids("give-ups"),
           ["not-five", "five-right", "five-line", "release-five"])
    s.lead("bank", "the new bank file of the payouts, release 1.2.0 of give-payouts",
           r"bank|file|reference|payouts?\W+(?:(?:release|version)\W+)?v?1\.2\.0|1\.2\.0\W+of\W+(?:give-)?payouts?"
           + ids("give-payouts"),
           ["before-bank", "bank-before", "bank-sums", "release-bank"])
    s.neighbour(SW, MATCHES)
    for number, (_, fault) in enumerate(lines, 1):
        s.report(number, fault)


# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
_PLACED_THEN = "the day an order of the fault was placed: what was written then was right"
_LEAFLET = "a leaflet of an order of the fault went in the bag that day, and it names the right charity"
NOT_SINCE = {
    "screen": {-7: _LEAFLET, -6: _LEAFLET},
    "ahead": {-54: _PLACED_THEN, -12: "the last day of a month in the calendar, a row the fault does not spoil",
              -8: "the customers were told that day, after the payout had taken the wrong charity",
              -4: "the match of that month was run by hand that day, long after the payout had taken the wrong charity"},
    "whole": {-23: _PLACED_THEN, -11: "a delivery, its leaflet or the first of two refunds: the money was not back in full yet"},
    "fiver": {-9: "the night run booked the whole euro that the gift had held since the door the day before", -6: _LEAFLET,
              -4: _LEAFLET},
    "late": {-26: _PLACED_THEN, -25: "an order of the fault was placed or booked that day, and the entry was right then",
             -23: "an order of the fault was booked that day, and the entry was right then",
             -13: "the first day the logs keep: a line of an order of the fault, written before the total changed"}}
