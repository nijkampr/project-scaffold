"""Six faults behind one list of complaints about the pickup lockers. Since day -11 a second supplier's walls read our
times on a Dutch clock. Since day -12 the first supplier's walls send a message again when we are slow to confirm, and
big orders go into two boxes: a repeated "opened" closes the order with one box still full, and which box was opened is
only in the log lines. The same two boxes are charged the fee for taking an order back twice. Since day -9 drivers move
parcels out of broken walls and the free days still count from the first box. Since day -10 a driver can call a return
off, and the books charge the shop for that message too. Since day -8 a day of storage costs 0.75, and the half that goes
to the shop is rounded down. The chilled compartments and the new wording of the text message are the false leads."""
import datetime as dt
from zoneinfo import ZoneInfo

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "locker_codes", "locker-codes", "gives a parcel in a locker wall its code and tells the wall"),
    (CO, "locker_extend", "locker-extend", "lets support give a code longer"),
    (CO, "locker_reminders", "locker-reminders", "reminds a customer whose parcel is still waiting"),
    (SW, "locker_returns", "locker-returns", "gives the money back for what was not collected"),
    (SW, "locker_fees", "locker-fees", "charges for a parcel that stays too long"),
    (LS, "locker_books", "locker-books", "charges a shop for the handling of a return"),
    (LS, "locker_shares", "locker-shares", "gives a shop its half of the storage fees"),
    (LS, "locker_rent", "locker-rent", "counts what the suppliers of the walls will bill"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_EVENTS = "checkout_api/locker_codes/events.py"
_PUSH = "checkout_api/locker_codes/push.py"
_RETURNS = "settlement_worker/locker_returns/run.py"
_FEES = "settlement_worker/locker_fees/run.py"
_BOOK = "ledger_service/locker_books/book.py"
_SHARE = "ledger_service/locker_shares/share.py"
FIRST_CODES = "codes: a code for each parcel in a wall"
EXTEND = "extend: support gives a code longer"
BOXES = "codes: a big order waits for its last door"
ROWS = "returns: one line per parcel, so the hall can tally"
CALLOFF = "returns: a driver can call one off"
RESCAN = "fees: a box scanned twice counts from the first scan"
BOOKS = "books: what a shop pays for a return"
SHARES = "shares: half of a storage fee for the shop"
CHILLED = "codes: a chilled parcel waits one day"
TEXT = "codes: the text says the day by its name"
ROUND = "codes: what ends today goes with the morning round"
REMIND = "reminders: one for a parcel that still waits"
RETURNS = "returns: what is not collected goes back"
FEE_INIT = "fees: what it costs to stay"
RENT = "rent: what the walls will bill"
CALL = "settlement_worker/locker_returns/calloff.py"

COMMITS = [
    (CO, "2026-01-08T10:15", "Femke Boersma", FIRST_CODES,
     _files(CO, "locker_codes", "push", "events", "expire", "text", "__main__") + ["config/locker_codes.json"]),
    (CO, "2026-01-15T16:40", "Femke Boersma", EXTEND, _files(CO, "locker_extend", "extend", "__main__")),
    (LS, "2026-01-21T11:05", "Bram Osei", BOOKS,
     _files(LS, "locker_books", "book", "statement", "__main__") + ["config/locker_books.json"]),
    (SW, "2026-01-22T09:30", "Lotte Verbeek", RETURNS,
     _files(SW, "locker_returns", "run", "send", "__main__") + ["config/locker_returns.json"]),
    (SW, "2026-01-23T14:50", "Lotte Verbeek", FEE_INIT,
     _files(SW, "locker_fees", "run", "collect", "__main__") + ["config/locker_fees.json"]),
    (LS, "2026-01-28T13:20", "Bram Osei", SHARES, _files(LS, "locker_shares", "share", "statement", "__main__")),
    (LS, "2026-02-02T15:45", "Bram Osei", RENT, _files(LS, "locker_rent", "count", "__main__")),
    (SW, "2026-02-09T10:10", "Lotte Verbeek", RESCAN, [
        (_FEES, "SELECT MAX(at) FROM puts", "SELECT MIN(at) FROM puts"),
        ("docs/locker_fees.md", "- `puts` has each scan of a driver, `parcels`",
         "- A driver who scans a box twice does not start the days again.\n- `puts` has each scan of a driver, `parcels`"),
        ("tests/test_locker_fees.py", "    def test_the_debit",
         "    def test_a_box_scanned_twice(self):\n"
         "        self.parcel(\"LP-1\", \"2026-01-23T09:00:00Z\", \"2026-01-20T09:00:00Z\", \"2026-01-21T09:00:00Z\")\n"
         "        run.run(self.conn, \"2026-01-24\", 100)\n"
         "        self.assertEqual(self.fees(), [(\"LP-1\", 2, 200, \"open\")])\n\n"
         "    def test_the_debit"),
    ]),
    (CO, "2026-02-16T14:25", "Femke Boersma", BOXES, [
        (_EVENTS, '    """A customer opened a box with the code of the order. Then the order is picked up."""\n',
         '    """A customer opened a box with the code of the order. The order is picked up when each box was opened."""\n'),
        (_EVENTS, '    conn.execute("UPDATE parcels SET state = \'collected\', done_at = ? WHERE order_no = ? AND state = '
         '\'waiting\'",\n                 (message["at"], message["order"]))\n',
         '    total = conn.execute("SELECT COUNT(*) FROM parcels WHERE order_no = ?", (message["order"],)).fetchone()[0]\n'
         '    seen = conn.execute("SELECT COUNT(*) FROM opens WHERE order_no = ?", (message["order"],)).fetchone()[0]\n'
         '    if seen >= total:\n'
         '        conn.execute("UPDATE parcels SET state = \'collected\', done_at = ? WHERE order_no = ? AND state = '
         '\'waiting\'",\n                     (message["at"], message["order"]))\n'),
        ("docs/locker_codes.md", "- A box that is opened is in `opens`.",
         "- An order can have more than one box. It is picked up when each of its boxes was opened; until then its code keeps\n"
         "  working.\n- A box that is opened is in `opens`."),
        ("tests/test_locker_codes.py", "    def test_what_stays_runs_out",
         "    def test_two_boxes_are_both_opened(self):\n"
         "        self.take()\n"
         "        self.take(parcel=\"LP-2\", box=4)\n"
         "        self.take(type=\"opened\", msg=\"m-2\", at=\"2026-01-20T17:00:00Z\")\n"
         "        self.assertEqual(self.row(\"SELECT state FROM parcels WHERE id = 'LP-2'\"), (\"waiting\",))\n"
         "        self.take(type=\"opened\", msg=\"m-3\", box=4, at=\"2026-01-20T17:00:30Z\")\n"
         "        self.assertEqual(self.row(\"SELECT COUNT(*) FROM parcels WHERE state = 'collected'\"), (2,))\n\n"
         "    def test_what_stays_runs_out"),
    ]),
    (CO, "2026-02-18T09:55", "Ilse Brouwer", REMIND, _files(CO, "locker_reminders", "remind", "__main__")),
    (SW, "2026-02-20T11:35", "Lotte Verbeek", ROWS, [
        (_RETURNS, '    """Makes the returns of the orders that ran out of time before day. Returns their ids."""\n',
         '    """Makes the returns of the parcels that ran out of time before day. Returns their ids."""\n'),
        (_RETURNS, '    rows = conn.execute(\n        "SELECT order_no, MIN(id) AS parcel, SUM(cents) AS cents, "\n        "MAX(refused_at IS NOT NULL AND refused_at < until) AS early FROM parcels WHERE state = \'expired\' AND done_at < ? AND "\n        "order_no NOT IN (SELECT order_no FROM returns) GROUP BY order_no ORDER BY parcel", (day,)).fetchall()\n',
         '    rows = conn.execute(\n        "SELECT *, refused_at IS NOT NULL AND refused_at < until AS early FROM parcels WHERE state = \'expired\' AND "\n        "done_at < ? AND id NOT IN (SELECT parcel FROM returns) ORDER BY id", (day,)).fetchall()\n'),
        (_RETURNS, '(ident, row["parcel"], row["order_no"], row["cents"], fee, day))',
         '(ident, row["id"], row["order_no"], row["cents"], fee, day))'),
        (_RETURNS, 'log.info("return made return=%s parcel=%s order=%s cents=%d fee=%d", ident, row["parcel"], row["order_no"],',
         'log.info("return made return=%s parcel=%s order=%s cents=%d fee=%d", ident, row["id"], row["order_no"],'),
        ("docs/locker_returns.md", "- At 02:30 the run makes the returns of what ran out of time on the days before. `cents` is "
         "what came back.\n", "- At 02:30 the run makes a return for each parcel that ran out of time on the days before, so that "
         "the hall can count\n  them in. `cents` is what came back.\n"),
        ("tests/test_locker_returns.py", "    def test_the_open_ones_are_sent",
         "    def test_two_parcels_are_two_returns(self):\n"
         "        self.parcel(\"LP-1\", \"TL1\", 2400)\n"
         "        self.parcel(\"LP-2\", \"TL1\", 1500)\n"
         "        run.run(self.conn, \"2026-01-23\")\n"
         "        self.assertEqual([row[:2] for row in self.rows()], [(\"TL1\", 2400), (\"TL1\", 1500)])\n\n"
         "    def test_the_open_ones_are_sent"),
    ]),
    (SW, "2026-02-27T15:10", "Lotte Verbeek", CALLOFF, [
        "settlement_worker/locker_returns/calloff.py",
        ("settlement_worker/locker_returns/__main__.py", "from settlement_worker.locker_returns import run, send, store",
         "from settlement_worker.locker_returns import calloff, run, send, store"),
        ("settlement_worker/locker_returns/__main__.py", "    args = parser.parse_args(argv)\n",
         "    off = sub.add_parser(\"calloff\", help=\"a driver found nothing to take back\")\n"
         "    off.add_argument(\"--return\", dest=\"ret\", required=True)\n"
         "    args = parser.parse_args(argv)\n"),
        ("settlement_worker/locker_returns/__main__.py", '    if args.command == "run":\n',
         '    if args.command == "calloff":\n        out.write("%d called off\\n" % calloff.run(conn, args.ret))\n'
         '    elif args.command == "run":\n'),
        ("docs/locker_returns.md", "\n## Putting a return right\n",
         "\nA driver who finds the box empty, or a customer standing at it, calls the return off while it is `open`: it gets the "
         "state\n`called_off`, nothing is paid and no fee, and the books get a message of kind `undo` for it:\nthe shop does not pay the handling of a return that is called off.\n\n## Putting a return "
         "right\n"),
    ]),
    (CO, "2026-03-02T10:40", "Femke Boersma", CHILLED, [
        ("config/locker_codes.json", '{"dry": 48}', '{"dry": 48, "chilled": 24}'),
        ("docs/locker_codes.md", "- When a parcel is put in, the code works",
         "- A parcel is `dry` or `chilled`: a chilled one waits a day, a dry one two.\n- When a parcel is put in, the code works"),
    ]),
    (CO, "2026-03-09T16:05", "Femke Boersma", TEXT, [
        ("checkout_api/locker_codes/text.py", '    return "Your order %s is in the locker. Code %s works until %s on %s." % (\n'
         '        order, code, moment.strftime("%H:%M"), moment.strftime("%d-%m"))\n',
         '    return "Your order %s is in the locker. Code %s works until %s %s at %s." % (\n'
         '        order, code, moment.strftime("%A"), moment.strftime("%d-%m"), moment.strftime("%H:%M"))\n'),
    ]),
    (CO, "2026-03-12T09:15", "Ilse Brouwer", ROUND, [
        ("checkout_api/locker_codes/expire.py", "import logging\n", "import datetime as dt\nimport logging\n"),
        ("checkout_api/locker_codes/expire.py", '    """Marks what was still waiting when its time ran out before day. Returns how many."""\n', '    """Marks what is still waiting and has no time left after day, in time for the returns of the morning. Returns how many."""\n'),
        ("checkout_api/locker_codes/expire.py", '    with conn:\n        many = ',
         '    eve = str(dt.date.fromisoformat(day) - dt.timedelta(days=1))\n    with conn:\n        many = '),
        ("checkout_api/locker_codes/expire.py", 'conn.execute("UPDATE parcels SET state = \'expired\', done_at = until WHERE state = \'waiting\' AND until < ?",\n                            (day + "T00:00:00Z",)).rowcount',
         'conn.execute("UPDATE parcels SET state = \'expired\', done_at = MIN(until, ?) WHERE state = \'waiting\' AND "\n                            "substr(until, 1, 10) <= ?", (eve + "T23:59:59Z", day)).rowcount'),
        ("tests/test_locker_codes.py", 'self.assertEqual(expire.run(self.conn, "2026-01-22"), 0)',
         'self.assertEqual(expire.run(self.conn, "2026-01-21"), 0)'),
    ]),
]
OBVIOUS = ("expired", "error", "warn", "refused", "late", "chilled")
GIVEAWAY = (r'parcel\["wall"\], parcel\["until"\], at', r"seen >= total", r"one line per parcel, so the hall",
            r"scanned twice counts from the first", r"SELECT MIN\(at\) FROM puts WHERE parcel = \?", r'"return", row\["msg"\]',
            r"waits for its last door",
            r"substr\(until, 1, 10\) <= \?", r"ends today goes with")
SOURCES = {
    "cause": [("HB-2710", r"(?m)^\s*20\. "), ("checkout-api/docs/locker_codes.md", r"with its own\s+clock"),
              ("HB-2711", r"own local time"), ("logs:locker-codes", r"valid_for_s="),
              ("checkout-api/docs/locker_codes.md", r"the day before"), ("deploys:locker-codes", r"1\.4\.0"),
              ("logs:locker-codes", r"type=opened wall=W-\d+ box="),
              ("settlement-worker/docs/locker_returns.md", r"for an order that is taken back"),
              ("HB-2713", r"an order is an order"), ("HB-2715", r"the days start again"),
              ("deploys:locker-fees", r"cents_per_day.*\b75\b"),
              ("settlement-worker/docs/locker_fees.md", r"box was opened"), ("HB-2717", r"`undo`")],
    "repair": [("HB-2719", r"as they stand"), ("checkout-api/docs/locker_codes.md", r"## Putting a parcel right"),
               ("checkout-api/docs/locker_codes.md", r"21:00"),
               ("settlement-worker/docs/locker_returns.md", r"## Putting a return right"),
               ("settlement-worker/docs/locker_fees.md", r"## Putting a fee right"),
               ("ledger-service/docs/locker_books.md", r"## Putting an entry right"),
               ("settlement-worker/docs/locker_returns.md", r"took back before it"),
               ("records:settlement-worker/locker_returns", r"'Ilse Brouwer'")],
    "sibling": [("HB-2718", r"Borgbox"), ("checkout-api/docs/locker_extend.md", r"the way the\s+locker codes do"),
                ("ledger-service/docs/locker_rent.md", r"meant to be that"),
                ("checkout-api/docs/locker_reminders.md", r"also when it was moved")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2710", r"chilled"),
               ("HB-2710", r"text message")],
}
REPAIRS = {"locker_codes": ("parcels", "pushes"), "locker_returns": ("returns", "repayments"),
           "locker_fees": ("fees", "repayments"), "locker_books": ("entries",)}
NIGHTLY = [(CO, "02:00", "python3 -m checkout_api.locker_codes --store {locker_codes} expire --day {tomorrow}"),
           (SW, "02:30", "python3 -m settlement_worker.locker_returns --store {locker_returns} run --day {tomorrow}"),
           (SW, "02:40", "python3 -m settlement_worker.locker_fees --store {locker_fees} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.locker_books --store {locker_books} book --day {tomorrow}"),
           (LS, "03:20", "python3 -m ledger_service.locker_shares --store {locker_shares} book --day {tomorrow}"),
           (LS, "03:30", "python3 -m ledger_service.locker_rent --store {locker_rent} run --day {tomorrow}"),
           (CO, "05:00", "python3 -m checkout_api.locker_reminders --store {locker_reminders} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00", "21:00")

NL = ZoneInfo("Europe/Amsterdam")
SHOPS = ("amersfoort", "deventer", "hoorn", "kampen", "sneek", "zeist")
PLACES = ("Station Noord", "Oude Haven", "Marktplein", "Busstation", "De Meent", "Kanaalweg", "Parkzicht", "Stadskwartier",
          "Molenpad", "Het Veld", "Dijkstraat", "Sportpark", "Westpoort", "Bongerd", "Spoorzone", "Havenkade", "Lindenhof",
          "Weteringplein")
KLUIS = ["W-%02d" % n for n in range(1, 13)]
BORG = ["B-%02d" % n for n in range(1, 7)]
CHILL_WALLS = ("W-03", "W-07")
FIRST_DAY, SPLIT_DAY, RETRY_DAY, BORG_DAY, CALL_DAY, MOVE_DAY, RATE_DAY, TEXT_DAY, CHILL_DAY = -16, -12, -12, -11, -10, -9, -8, -7, -6
ROUND_FIRST = -4  # the first night the round also takes what ends that day
HANDLING, TAKEBACK, OLD_RATE, NEW_RATE = 125, 350, 100, 75
SEC, HOUR, DAY = 1000, 3600 * 1000, 24 * 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def moment(ms):
    return dt.datetime.fromtimestamp(ms // 1000, dt.timezone.utc)


def offset(ms):
    """How far a Dutch clock is ahead of UTC at a moment, in milliseconds."""
    return int(moment(ms).astimezone(NL).utcoffset().total_seconds()) * 1000


def date_nl(ms):
    return moment(ms).astimezone(NL).date()


def clock_nl(ms):
    return moment(ms).astimezone(NL).strftime("%H:%M")


def day_nl(ms):
    return moment(ms).astimezone(NL).strftime("%d-%m")


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


class World:
    """What happens at the walls, and what the released code makes of it."""

    def __init__(self, s):
        self.s, self.orders, self.parcels, self.messages = s, [], [], []
        self.t0 = s.at(0)

    def dayno(self, ms):
        return (ms - self.t0) // DAY

    # -- the customers ----------------------------------------------------------------------------

    def happen(self):
        s, numbers = self.s, set()
        for day in range(FIRST_DAY, 1):
            r = s.stream("orders", day)
            many = r.between(94, 104) * (60 if weekday(day) == 6 else 100) // 100
            forced = {"late-split": 3 if day == SPLIT_DAY else 0, "slow-split": 2 if SPLIT_DAY <= day <= -7 else 0, "long-move": 4 if MOVE_DAY <= day <= -4 else 0,
                      "ending": 3 if -6 <= day <= -3 else 0, "unfetched": 3 if -6 <= day <= -3 else 0,
                      "stays": 1 if day >= SPLIT_DAY and day <= -3 else 0,
                      "call": 2 if day >= CALL_DAY - 2 and day <= -3 else 0, "early": 2 if BORG_DAY <= day <= -2 else 0,
                      "cold-late": 2 if CHILL_DAY <= day <= -5 else 0}
            for ms in sorted(s.at(day, "06:00") + r.between(0, 11 * HOUR) for _ in range(many)):
                number = "TL%08d" % r.between(20000000, 89999999)
                if ms <= s.end - 600 * SEC and number not in numbers:
                    numbers.add(number)
                    self.order(r, day, ms, number, forced)
        self.parcels.sort(key=lambda p: p["puts"][0]["ms"])
        for n, parcel in enumerate(self.parcels, s.stream("parcel ids").between(52000, 56000)):
            parcel["id"] = "LP-%d" % n

    def order(self, r, day, ms, number, forced):
        borg = day >= BORG_DAY and r.chance(0.28)
        chill = day >= CHILL_DAY and r.chance(0.5)
        wall = r.pick(BORG if borg else CHILL_WALLS if chill and r.chance(0.5) else KLUIS)
        chill = chill and wall in CHILL_WALLS
        split = not borg and not chill and day >= SPLIT_DAY and r.chance(0.16)
        kind = None
        for name in ("late-split", "slow-split", "long-move", "ending", "unfetched", "stays", "call", "early", "cold-late"):
            if forced[name]:
                forced[name], kind = forced[name] - 1, name
                break
        if kind:
            borg = kind == "early"
            chill = False
            wall = r.pick(BORG if borg else KLUIS)
            if kind == "cold-late":
                chill, wall = True, r.pick(CHILL_WALLS)
            split = kind in ("late-split", "slow-split", "stays")
        order = {"order": number, "shop": r.pick(SHOPS), "parcels": [], "day": day, "split": split, "borg": borg}
        self.orders.append(order)
        hold = 24 if chill else 48
        move = None
        if kind == "long-move":
            move = ms + r.between(43 * HOUR, 46 * HOUR)
        elif day >= MOVE_DAY and day <= -4 and not borg and not chill and not split and not kind and r.chance(0.05):
            move = ms + r.between(4 * HOUR, 30 * HOUR)
        for n in range(2 if split else 1):
            box = r.between(1, 30) + 30 * n
            parcel = {"order": order, "wall": wall, "box": box, "kind": "chilled" if chill else "dry",
                      "cents": r.between(1200, 6400), "puts": [{"ms": ms + n * 40 * SEC, "wall": wall, "box": box}],
                      "refused": None, "opened": None, "closed": None}
            order["parcels"].append(parcel)
            self.parcels.append(parcel)
        if not split and not move and kind != "cold-late" and r.chance(0.025):
            self.put_again(order["parcels"][0], ms + r.between(120, 600) * SEC, wall, order["parcels"][0]["box"])
        if move:
            other = r.pick([w for w in KLUIS if w != wall])
            self.put_again(order["parcels"][0], move, other, r.between(1, 60))
        start = order["parcels"][-1]["puts"][-1]["ms"]
        until = start + hold * HOUR
        for parcel in order["parcels"]:
            parcel["until"] = parcel["puts"][-1]["ms"] + hold * HOUR
        wall_end = until - (offset(until) if borg else 0)

        def usual():
            roll = r.between(0, 99)
            if roll < 55:
                return r.between(HOUR // 3, 10 * HOUR)
            if roll < 85:
                return r.between(10 * HOUR, min(28, hold - 3) * HOUR)
            return r.between(min(28, hold - 8) * HOUR, (hold - 3) * HOUR)

        roll, visit = r.between(0, 99), None
        if move:
            visit = start + (r.between(17 * HOUR, 27 * HOUR) if kind == "long-move" else usual())
        elif kind == "late-split":
            visit = start + r.between(44 * HOUR, 46 * HOUR)
        elif kind == "slow-split":
            visit = start + r.between(HOUR, 6 * HOUR)
        elif kind == "ending":
            visit = until - r.between(HOUR, 2 * HOUR)
        elif kind == "unfetched":
            visit = None
        elif kind == "stays":
            visit = None
        elif kind == "call":
            visit = None
        elif kind == "early":
            visit = until - r.between(120 * SEC, offset(until) - 120 * SEC)
        elif kind == "cold-late":
            visit = until + r.between(HOUR // 2, 10 * HOUR)
        elif borg and roll < 8:
            visit = until - r.between(120 * SEC, offset(until) - 120 * SEC)
        elif roll < (24 if split else 14):
            visit = None
        elif roll < (27 if split else 18):
            visit = until + r.between(HOUR // 2, 14 * HOUR)
        else:
            visit = start + usual()
        if visit is not None and visit >= self.t0 and (move or kind == "long-move"):
            visit = None  # one that was moved has been collected before today, or not at all
        day_of_end = self.dayno(until)
        gone = self.s.at(day_of_end, "02:00") + 3000 if ROUND_FIRST <= day_of_end <= 0 else None
        if gone is not None and gone < until and (visit is None or visit > gone):
            order["gone"] = gone
            for p in order["parcels"]:
                p["gone"] = gone
            if visit is not None and visit <= self.s.end:
                self.message(visit, "refused", order["parcels"][0], reason="expired")
                for p in order["parcels"]:
                    p["refused"] = visit
                if visit < until:
                    order["early"] = visit
            return
        if visit is None:
            return
        if visit >= wall_end:
            parcel = order["parcels"][0]
            self.message(visit, "refused", parcel, reason="expired")
            if visit < until and visit <= self.s.end:
                order["early"] = visit
            for p in order["parcels"]:
                p["refused"] = visit
            return
        if not split:
            parcel = order["parcels"][0]
            sent = self.message(visit, "opened", parcel)
            if sent and not borg and visit >= self.s.at(RETRY_DAY) and r.chance(0.07):
                self.message(visit + r.between(4, 9) * SEC, "opened", parcel, again=sent)
            return
        first, second = order["parcels"] if r.chance(0.5) else order["parcels"][::-1]
        if not self.message(visit, "opened", first):
            return
        if kind == "slow-split":
            again = start + r.between(44 * HOUR, 46 * HOUR)
        else:
            later = r.chance(0.08) and visit + 10 * HOUR < until
            again = visit + (r.between(2 * HOUR, 9 * HOUR) if later else r.between(12, 60) * SEC)
            if gone is not None and again > gone and visit < gone:
                again = visit + r.between(12, 60) * SEC
        self.message(again, "opened", second)

    def put_again(self, parcel, ms, wall, box):
        if ms <= self.s.end:
            parcel["puts"].append({"ms": ms, "wall": wall, "box": box})
            parcel["moved"] = parcel.get("moved") or (wall, box) != (parcel["wall"], parcel["box"])
            parcel["wall"], parcel["box"] = wall, box

    def message(self, ms, kind, parcel, reason=None, again=None):
        if ms > self.s.end:
            return None
        found = {"ms": ms, "type": kind, "parcel": parcel, "wall": parcel["wall"], "box": parcel["box"], "reason": reason,
                 "again": again}
        self.messages.append(found)
        return found

    # -- the released code ------------------------------------------------------------------------

    def settle(self):
        """The messages in the order they came, with their numbers, and the state of each parcel this morning."""
        r = self.s.stream("messages")
        for parcel in self.parcels:
            for put in parcel["puts"]:
                self.messages.append({"ms": put["ms"], "type": "put", "parcel": parcel, "wall": put["wall"], "box": put["box"],
                                      "reason": None, "again": None, "put": put})
        self.messages.sort(key=lambda m: m["ms"])
        number, seqs, opened = r.between(410000, 440000), {}, {}
        for m in self.messages:
            number += r.between(1, 3)
            m["msg"] = "WM-%d" % number
            if m["again"]:
                m["seq"] = m["again"]["seq"]
            else:
                seqs[m["wall"]] = seqs.get(m["wall"], r.between(1000, 9000)) + 1
                m["seq"] = seqs[m["wall"]]
            if m["type"] == "opened" and not m["again"]:
                order = m["parcel"]["order"]
                opened[order["order"]] = opened.get(order["order"], 0) + 1
                if opened[order["order"]] >= len(order["parcels"]):
                    for p in order["parcels"]:
                        if p["closed"] is None:
                            p["closed"] = m["ms"]
                m["parcel"]["opened"] = m["parcel"]["opened"] or m["ms"]
        for p in self.parcels:
            p["start"] = p["puts"][-1]["ms"]
            if p["closed"] is not None:
                p["state"], p["done"] = "collected", p["closed"]
            elif p.get("gone"):  # the round writes the end of the day before, so that the returns of the morning take it
                p["state"], p["done"] = "expired", self.s.at(self.dayno(p["gone"])) - SEC
            elif p["until"] < self.t0:
                p["state"], p["done"] = "expired", p["until"]
            else:
                p["state"], p["done"] = "waiting", None
            p["run"] = None if p["state"] != "expired" else self.dayno(p["gone"]) if p.get("gone") else self.dayno(p["until"]) + 1


def walls(s, store, columns):
    rows = [(wall, "kluiswand" if wall in KLUIS else "borgbox", PLACES[n]) for n, wall in enumerate(KLUIS + BORG)]
    store.executemany("INSERT INTO walls VALUES (%s)" % ", ".join("?" * columns), [row[:columns] for row in rows])


def clearing(w, p, ms):
    """What a log line of a dry parcel that was harmed also shows about the two suspicions."""
    if p["kind"] != "dry":
        return []
    return ["chill-dry"] + ["chill-early"] * (w.dayno(ms) < CHILL_DAY) + ["text-early"] * (ms < w.s.at(TEXT_DAY, "04:30"))


def codes(s, w):
    """The store and the log of the codes."""
    store, r = s.store(CO, "locker_codes"), s.stream("codes")
    walls(s, store, 3)
    number = r.between(70100, 74000)
    for m in w.messages:
        p, ms = m["parcel"], m["ms"]
        order = p["order"]
        say = lambda at, part, text, *tags: s.log("locker-codes", "lc-1", at, "INFO", part, text, *tags)
        tags = []
        if m["type"] == "put":
            number += 1
            ident = "PS-%d" % number
            until = m["put"]["ms"] + (24 if p["kind"] == "chilled" else 48) * HOUR
            borg = m["wall"] in BORG
            m["put"].update(push=ident, until=until)
            left = (until - (offset(until) if borg else 0) - ms) // 1000
            store.execute("INSERT INTO pushes VALUES (?, ?, ?, ?, ?)", (ident, p["id"], m["wall"], s.stamp(until), s.stamp(ms)))
            if borg:
                s.mark(ident, "clock-rec", "short-pushes")
            elif len(p["puts"]) > 1 and m["put"] is not p["puts"][0] and p.get("moved"):
                tags = ["moved-log"]
            say(ms + 20, "push", "push sent push=%s parcel=%s wall=%s until=%s" % (ident, p["id"], m["wall"], s.stamp(until)),
                *(["clock-log"] + clearing(w, p, ms) if borg else []))
            say(ms + r.between(300, 2500), "events", "push taken push=%s wall=%s valid_for_s=%d" % (ident, m["wall"], left),
                *(["clock-log", "short-acks"] + clearing(w, p, ms) if borg else []))
            say(ms + r.between(2600, 9000), "text", "text sent order=%s until=%s on %s" % (order["order"], clock_nl(until),
                                                                                      day_nl(until)),
                *(clearing(w, p, ms) if borg else []))
        elif m["type"] == "opened":
            store.execute("INSERT INTO opens VALUES (?, ?, ?)", (m["msg"], order["order"], s.stamp(ms)))
            if order.get("slow"):
                tags = ["slow-log"]
                s.mark(m["msg"], "slow-rec")
        else:
            store.execute("INSERT INTO knocks VALUES (?, ?, ?, ?, ?)", (m["msg"], order["order"], m["wall"], s.stamp(ms),
                                                                      m["reason"]))
            if order.get("early") == ms:
                tag = "round" if order.get("gone") else "clock"
                s.mark(m["msg"], tag + "-rec")
                tags = [tag + "-log"]
        if tags and tags[0] in ("clock-log", "round-log", "slow-log"):
            tags = tags + clearing(w, p, ms)
        say(ms, "events", "message taken msg=%s type=%s wall=%s box=%d" % (m["msg"], m["type"], m["wall"], m["box"]), *tags)
    for p in w.parcels:
        order = p["order"]
        store.execute("INSERT INTO parcels VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            p["id"], order["order"], order["shop"], p["wall"], p["box"], p["kind"], p["cents"], s.stamp(p["start"]),
            s.stamp(p["until"]), p["state"], None if p["done"] is None else s.stamp(p["done"])))
        if p.get("gone"):
            s.mark(p["id"], "round-rec")
        elif order.get("early") and p["state"] == "expired":
            s.mark(p["id"], "clock-rec")
    for day in range(FIRST_DAY, 1):
        many = sum(p["run"] == day for p in w.parcels)
        s.log("locker-codes", "lc-1", s.at(day, "02:00") + r.between(300, 3000), "INFO", "expire",
              "expired parcels=%d day=%s" % (many, s.day(day)), *(["round-log"] if day >= ROUND_FIRST else []))
    opened = sorted((p["id"], s.stamp(p["opened"])) for p in w.parcels
                    if p["order"]["split"] and p["opened"] and p["opened"] >= s.at(-13))
    s.sheet("opened", "parcel,at\n" + "".join("%s,%s\n" % row for row in opened))
    store.commit()


def extensions(s, w):
    """What support gave longer: only at the walls of the first supplier so far."""
    store, r = s.store(CO, "locker_extend"), s.stream("extensions")
    walls(s, store, 2)
    fit = [p for p in w.parcels if p["state"] == "collected" and p["wall"] in KLUIS and p["done"] - p["start"] > 20 * HOUR
           and len(p["order"]["parcels"]) == 1]
    given = fit[2::6]
    keep = {p["id"] for p in given}
    for p in w.parcels:
        if p["id"] in keep or w.dayno(p["start"]) >= -2:
            store.execute("INSERT INTO parcels VALUES (?, ?, ?, ?)", (p["id"], p["order"]["order"], p["wall"], s.stamp(p["until"])))
    for n, p in enumerate(given, 1):
        at = p["start"] + r.between(10 * HOUR, 19 * HOUR)
        until = s.stamp(p["until"] + 24 * HOUR)
        store.execute("UPDATE parcels SET until = ? WHERE id = ?", (until, p["id"]))
        store.execute("INSERT INTO extensions VALUES (?, ?, ?, ?, ?)", ("EX-%d" % n, p["id"], until, "Ilse Brouwer", s.stamp(at)))
        store.execute("INSERT INTO pushes VALUES (?, ?, ?, ?, ?)", ("PX-%d" % n, p["id"], p["wall"], until, s.stamp(at)))
        s.log("locker-extend", "le-1", at, "INFO", "extend", "extended extension=EX-%d parcel=%s wall=%s until=%s push=PX-%d" % (
            n, p["id"], p["wall"], until, n))
    store.commit()


def reminders(s, w):
    store, r = s.store(CO, "locker_reminders"), s.stream("reminders")
    for m in w.messages:
        if m["type"] == "put":
            store.execute("INSERT INTO puts VALUES (?, ?, ?, ?, ?)", (m["msg"], m["parcel"]["id"], m["wall"], m["box"],
                                                                    s.stamp(m["ms"])))
    for p in w.parcels:
        if p["done"] is not None:
            store.execute("INSERT INTO done VALUES (?, ?)", (p["id"], s.stamp(p["done"])))
    reminded = set()
    for day in range(FIRST_DAY + 2, 1):
        run, ms = s.at(day, "05:00"), s.at(day, "05:00") + r.between(300, 2000)
        for p in sorted(w.parcels, key=lambda p: p["id"]):
            if p["id"] in reminded or p["puts"][0]["ms"] >= s.at(day - 1) or (p["done"] is not None and p["done"] < run):
                continue
            reminded.add(p["id"])
            ms += r.between(5, 40)
            store.execute("INSERT INTO reminders VALUES (?, ?)", (p["id"], s.day(day)))
            s.log("locker-reminders", "lr-1", ms, "INFO", "remind", "reminder sent parcel=%s first=%s" % (
                p["id"], s.stamp(p["puts"][0]["ms"])))
    store.commit()


def returns(s, w):
    """The returns, their transfer, the ones a driver called off and what support paid back."""
    store, r = s.store(SW, "locker_returns"), s.stream("returns")
    for p in w.parcels:
        order = p["order"]
        store.execute("INSERT INTO parcels VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            p["id"], order["order"], p["wall"], p["kind"], p["cents"], s.stamp(p["until"]), p["state"],
            None if p["done"] is None else s.stamp(p["done"]),
            None if p["refused"] is None or p["refused"] > s.end else s.stamp(p["refused"])))
        s.log("locker-returns", "rt-1", p["start"] + r.between(60, 3000) * SEC, "INFO", "feed",
              "parcel taken over parcel=%s order=%s wall=%s cents=%d" % (p["id"], order["order"], p["wall"], p["cents"]))
    number, made = r.between(30100, 34000), []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:30") + r.between(400, 2000)
        for p in sorted(w.parcels, key=lambda p: p["id"]):
            if p["state"] == "expired" and w.dayno(p["done"]) < day:
                if "ret" in p:
                    continue
                number, ms = number + 1, ms + r.between(3, 40)
                p["ret"] = {"id": "RT-%d" % number, "parcel": p, "day": day, "state": "open", "sent": None, "line": ms,
                            "fee": 0 if p["order"].get("early") else TAKEBACK, "off": None, "repaid": 0,
                            "gone": bool(p.get("gone"))}
                made.append(p["ret"])
        if weekday(day) in (0, 2) and s.at(day, "06:00") <= s.end:
            out = [x for x in made if x["state"] == "open"]
            for x in out:
                x["state"], x["sent"] = "sent", day
            s.log("locker-returns", "rt-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "send",
                  "transfer sent returns=%d cents=%d" % (len(out), sum(x["parcel"]["cents"] - x["fee"] for x in out)))
        if CALL_DAY <= day < 0:  # the drivers come in the morning, and find some boxes empty
            tried = [x for x in made if x["day"] == day and x["state"] == "open" and len(x["parcel"]["order"]["parcels"]) == 1
                     and not x["parcel"]["order"].get("early") and not x["gone"]]
            for x in tried[:1] + [x for x in tried[1:] if r.chance(0.25)]:
                x["state"], x["off"] = "called_off", s.at(day, "08:00") + r.between(0, 8 * HOUR)
    orders = {}
    for x in made:
        orders.setdefault(x["parcel"]["order"]["order"], []).append(x)
    for x in made:
        p, order = x["parcel"], x["parcel"]["order"]
        rows = [y for y in orders[order["order"]] if y["state"] != "called_off"]
        x["twice"] = x["state"] != "called_off" and len(rows) > 1
    sent = [o for o, rows in sorted(orders.items()) if rows[0]["twice"] and rows[0]["state"] == "sent"]
    hand = [orders[o][0] for o in sent[2::4][:3]]
    for n, x in enumerate(hand):
        x["repaid"] = TAKEBACK
    for x in made:
        p, order = x["parcel"], x["parcel"]["order"]
        tags = []
        if x["twice"]:
            s.mark(x["id"], "twice-rec")
            s.mark(p["id"], "twice-rec")
            tags = ["twice-log"] + clearing(w, p, x["line"])
        if x["gone"] and x["fee"]:
            s.mark(x["id"], "round-rec")
            tags = tags + ["round-log"] + clearing(w, p, p["gone"])
        store.execute("INSERT INTO returns VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
            x["id"], p["id"], order["order"], p["cents"], x["fee"], s.day(x["day"]), x["state"],
            None if x["sent"] is None else s.day(x["sent"])))
        s.log("locker-returns", "rt-1", x["line"], "INFO", "run", "return made return=%s parcel=%s order=%s cents=%d fee=%d" % (
            x["id"], p["id"], order["order"], p["cents"], x["fee"]), *tags)
        if x["state"] == "called_off":
            s.log("locker-returns", "rt-1", x["off"], "INFO", "calloff", "return called off return=%s done=1" % x["id"],
                  "undo-log", *clearing(w, p, x["off"]))
    for n, x in enumerate(hand):
        store.execute("INSERT INTO repayments VALUES (?, ?, ?, 'Ilse Brouwer')", (x["id"], TAKEBACK, s.day(-1)))
    store.commit()
    w.returns, w.hand = made, hand


def fees(s, w):
    store, r = s.store(SW, "locker_fees"), s.stream("fees")
    for m in w.messages:
        if m["type"] == "put":
            store.execute("INSERT INTO puts VALUES (?, ?, ?, ?, ?)", (m["msg"], m["parcel"]["id"], m["wall"], m["box"],
                                                                    s.stamp(m["ms"])))
            if m["parcel"].get("moved") and m["put"] is not m["parcel"]["puts"][0]:
                s.mark(m["msg"], "moved-rec")
    for p in w.parcels:
        store.execute("INSERT INTO parcels VALUES (?, ?, ?, ?)", (p["id"], p["order"]["order"], p["state"],
                                                                None if p["done"] is None else s.stamp(p["done"])))
    number, made = r.between(61000, 66000), []
    for day in range(FIRST_DAY + 1, 1):
        ms = s.at(day, "02:40") + r.between(400, 2000)
        rate = NEW_RATE if day >= RATE_DAY else OLD_RATE
        for p in sorted(w.parcels, key=lambda p: p["id"]):
            if p["state"] != "collected" or w.dayno(p["done"]) >= day or "fee" in p:
                continue
            days = (date_nl(p["done"]) - date_nl(p["puts"][0]["ms"])).days - 1
            if days < 1:
                continue
            number, ms = number + 1, ms + r.between(3, 40)
            here = [x["ms"] for x in p["puts"] if (x["wall"], x["box"]) == (p["wall"], p["box"])]
            right = max(0, (date_nl(p["opened"] or p["done"]) - date_nl(min(here))).days - 1) * rate
            out = next((d for d in range(day, 1) if weekday(d) == 2 and s.at(d, "06:00") <= s.end), None)
            p["fee"] = {"id": "SF-%d" % number, "parcel": p, "day": day, "days": days, "cents": days * rate, "right": right,
                        "collected": out, "repaid": 0, "line": ms}
            made.append(p["fee"])
        if weekday(day) == 2 and s.at(day, "06:00") <= s.end:
            s.log("locker-fees", "sf-1", s.at(day, "06:00") + r.between(300, 3000), "INFO", "collect", "debit sent fees=%d" % sum(
                f["collected"] == day for f in made))
    wrong = [f for f in made if f["cents"] != f["right"]]
    hand = [f for f in wrong if f["collected"] is not None and not f["parcel"]["order"]["split"]][3::4][:2]
    for f in wrong:
        tag = "slow" if f["parcel"]["order"]["split"] else "moved"
        f["tag"] = tag
        s.mark(f["id"], tag + "-rec")
        s.mark(f["parcel"]["id"], tag + "-rec")
    for f in made:
        p = f["parcel"]
        store.execute("INSERT INTO fees VALUES (?, ?, ?, ?, ?, ?, ?)", (
            f["id"], p["id"], f["cents"], f["days"], s.day(f["day"]), "open" if f["collected"] is None else "collected",
            None if f["collected"] is None else s.day(f["collected"])))
        s.log("locker-fees", "sf-1", f["line"], "INFO", "run", "fee made fee=%s parcel=%s order=%s days=%d cents=%d" % (
            f["id"], p["id"], p["order"]["order"], f["days"], f["cents"]),
              *([f["tag"] + "-log"] + clearing(w, p, f["line"]) if f["cents"] != f["right"] else []))
    for f in hand:
        f["repaid"] = f["cents"] - f["right"]
        store.execute("INSERT INTO repayments VALUES (?, ?, ?, 'Ilse Brouwer')", (f["id"], f["repaid"], s.day(-1)))
    for p in w.parcels:
        for x in p["puts"]:
            s.log("locker-fees", "sf-1", x["ms"] + r.between(60, 3000) * SEC, "INFO", "feed",
                  "scan taken over parcel=%s wall=%s box=%d" % (p["id"], x["wall"], x["box"]),
                  *(["moved-log"] if "fee" in p and p["fee"].get("tag") == "moved" else []))
    store.commit()
    w.fees = made


def books(s, w):
    store, r = s.store(LS, "locker_books"), s.stream("books")
    came = []
    for x in w.returns:
        came.append((x["line"] + r.between(200, 900), "return", x))
        if x["off"] is not None:
            came.append((x["off"] + r.between(5, 90) * SEC, "undo", x))
    number, entry, entries = r.between(81000, 86000), r.between(91000, 96000), []
    for ms, kind, x in sorted(came, key=lambda c: c[0]):
        number += r.between(1, 3)
        order = x["parcel"]["order"]
        msg = "LM-%d" % number
        day = w.dayno(ms) if ms < s.at(w.dayno(ms), "03:10") else w.dayno(ms) + 1
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?)", (msg, kind, x["id"], order["order"], order["shop"],
                                                                       s.day(w.dayno(ms))))
        s.log("locker-books", "lb-1", ms, "INFO", "feed", "message taken msg=%s kind=%s ref=%s order=%s" % (
            msg, kind, x["id"], order["order"]), *(["undo-log"] + clearing(w, x["parcel"], ms) if kind == "undo" else []))
        if day > 0:
            continue
        entry += 1
        row = {"id": "LE-%d" % entry, "shop": order["shop"], "kind": kind, "msg": msg, "ret": x, "day": day}
        entries.append(row)
        tags = ["undo-log"] if kind == "undo" else []
        if kind == "undo":
            for ident in (row["id"], msg, x["id"]):
                s.mark(ident, "undo-rec")
        store.execute("INSERT INTO entries VALUES (?, ?, 'return', ?, ?, ?, ?, ?, NULL)", (
            row["id"], row["shop"], msg, x["id"], order["order"], -HANDLING, s.day(day)))
        s.log("locker-books", "lb-1", s.at(day, "03:10") + r.between(300, 9000), "INFO", "book",
              "entry booked entry=%s kind=return msg=%s ref=%s shop=%s cents=%d" % (row["id"], msg, x["id"], row["shop"],
                                                                                  -HANDLING), *tags)
    for monday in (-11, -4):
        for shop in SHOPS:
            many = sum(e["shop"] == shop and monday - 7 <= e["day"] < monday for e in entries)
            if many:
                ident = "SB-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), -HANDLING * many,
                                                                             s.day(monday)))
                s.log("locker-books", "lb-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, -HANDLING * many))
    store.commit()
    w.entries = entries


def shares(s, w):
    store, r = s.store(LS, "locker_shares"), s.stream("shares")
    number, found = r.between(21000, 26000), []
    for f in w.fees:
        order = f["parcel"]["order"]
        number += 1
        cents = (f["cents"] + 1) // 2
        row = {"id": "SH-%d" % number, "fee": f, "shop": order["shop"], "cents": cents, "day": f["day"]}
        found.append(row)
        store.execute("INSERT INTO incoming VALUES (?, ?, ?, ?, ?)", (f["id"], order["order"], order["shop"], f["cents"],
                                                                    s.day(f["day"])))
        store.execute("INSERT INTO shares VALUES (?, ?, ?, ?, ?, NULL)", (row["id"], row["shop"], f["id"], cents, s.day(f["day"])))
        s.log("locker-shares", "ls-1", s.at(f["day"], "03:20") + r.between(300, 9000), "INFO", "share",
              "share booked share=%s fee=%s shop=%s cents=%d" % (row["id"], f["id"], row["shop"], cents))
    for monday in (-11, -4):
        for shop in SHOPS:
            rows = [x["cents"] for x in found if x["shop"] == shop and monday - 7 <= x["day"] < monday]
            if rows:
                ident = "SS-%s-%s" % (shop, s.day(monday - 7).replace("-", ""))
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (ident, shop, s.day(monday - 7), sum(rows),
                                                                             s.day(monday)))
                s.log("locker-shares", "ls-1", s.at(monday, "07:00") + r.between(300, 9000), "INFO", "statement",
                      "statement sent statement=%s cents=%d" % (ident, sum(rows)))
    store.commit()
    w.shares = found


def rent(s, w):
    store, r = s.store(LS, "locker_rent"), s.stream("rent")
    per = {}
    for m in w.messages:
        supplier = "kluiswand" if m["wall"] in KLUIS else "borgbox"
        store.execute("INSERT INTO movements VALUES (?, ?, ?, ?, ?, ?)", (m["msg"], m["wall"], supplier, m["box"], m["seq"],
                                                                        s.stamp(m["ms"])))
        if m["ms"] < s.at(0):
            per[(w.dayno(m["ms"]), supplier)] = per.get((w.dayno(m["ms"]), supplier), 0) + 1
    for (day, supplier), many in sorted(per.items()):
        store.execute("INSERT INTO costs VALUES (?, ?, ?, ?)", (supplier, s.day(day), many, many * 2))
        s.log("locker-rent", "lt-1", s.at(day + 1, "03:30") + r.between(300, 3000), "INFO", "count",
              "cost counted supplier=%s day=%s movements=%d" % (supplier, s.day(day), many))
    store.commit()


def background(s):
    hosts = (("lc-1", "locker-codes"), ("le-1", "locker-extend"), ("lr-1", "locker-reminders"), ("rt-1", "locker-returns"),
             ("sf-1", "locker-fees"), ("lb-1", "locker-books"), ("ls-1", "locker-shares"), ("lt-1", "locker-rent"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 10):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for n, wall in enumerate(KLUIS + BORG):
            if wall in BORG and day < BORG_DAY:
                continue
            free = 30 + r.between(0, 20)
            for tick in range(n % 10, 24 * 60, 10):
                free = max(3, min(58, free + r.between(-2, 2)))
                s.log("locker-codes", "lc-1", s.at(day) + tick * 60000 + r.between(0, 3000), "INFO", "gateway",
                      "wall alive wall=%s free=%d" % (wall, free))
        for _ in range(r.between(4, 11)):
            s.log("locker-codes", "lc-1", s.at(day) + r.between(0, DAY - 1), "WARN", "gateway",
                  "wall slow to answer wall=%s ms=%d" % (r.pick(KLUIS), r.between(2000, 9000)))
        for _ in range(r.between(3, 8)):
            s.log("locker-returns", "rt-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "parcels taken over late seconds=%d" % r.between(20, 400))


def faults_of(w, order):
    """The faults that touch anything an order has. A report about it may have one of them behind it, or none."""
    found = set()
    parcels = order["parcels"]
    if any(x["wall"] in BORG for p in parcels for x in p["puts"]):
        found.add("clock")
    if any(p.get("gone") for p in parcels):
        found.add("round")
    if any(p.get("ret", {}).get("twice") for p in parcels):
        found.add("restock")
    for p in parcels:
        if "fee" in p and p["fee"]["cents"] != p["fee"]["right"]:
            found.add(p["fee"]["tag"])
    if any(e["kind"] == "undo" and e["ret"]["parcel"]["order"] is order for e in w.entries):
        found.add("undo")
    return found


def resent(w, order):
    return any(m["again"] and m["parcel"]["order"] is order for m in w.messages)


def complaints(s, w):
    """The numbered list of HB-2710: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()

    def pick(fault, test):
        found = next(o for o in w.orders if o["order"] not in used and faults_of(w, o) == ({fault} if fault else set())
                     and test(o))
        used.add(found["order"])
        return found

    first = lambda o: o["parcels"][0]
    single = lambda o: len(o["parcels"]) == 1
    ret = lambda o: first(o).get("ret")
    fee = lambda o: first(o).get("fee")
    plain = lambda o: single(o) and not first(o).get("moved") and len(first(o)["puts"]) == 1 and not resent(w, o)
    town = lambda o: o["shop"].capitalize()
    said = lambda o: "%s on %s" % (clock_nl(first(o)["until"]), day_nl(first(o)["until"]))

    o1 = pick("clock", lambda o: o.get("early") and ret(o) and ret(o)["state"] == "sent")
    l1 = ("Order %s, our text said the code works until %s. At %s the wall said it had run out." % (
        o1["order"], said(o1), clock_nl(o1["early"])), "clock")
    o2 = pick("clock", lambda o: o.get("early") and ret(o) and ret(o)["state"] == "sent")
    l2 = ("Order %s, he was at the wall in time and could not get it, and now it has gone back to the shop." % o2["order"],
          "clock")
    o3 = pick("clock", lambda o: o.get("early") and first(o)["state"] == "expired" and w.dayno(o["early"]) >= -8)
    l3 = ("Shop in %s: the wall turned our customer of order %s away before the time on his phone." % (town(o3), o3["order"]),
          "clock")
    taken = lambda o: single(o) and o.get("gone") and ret(o) and ret(o)["state"] == "sent"
    o4 = pick("round", lambda o: taken(o) and o.get("early"))
    l4 = ("Order %s, our text said the code works until %s. At %s, well before that, the wall said it had run out." % (
        o4["order"], said(o4), clock_nl(o4["early"])), "round")
    o5 = pick("round", lambda o: taken(o) and not o.get("early") and not first(o)["refused"] and ret(o)["fee"])
    l5 = ("Order %s, %s kept off for not collecting it. He says he had until %s to go." % (
        o5["order"], euro(TAKEBACK), said(o5)), "round")
    o21 = pick("round", lambda o: single(o) and o.get("gone") and ret(o) and not first(o)["refused"])
    l21 = ("Shop in %s: order %s was back with us before the time you gave our customer had passed." % (
        town(o21), o21["order"]), "round")
    both = lambda o: not single(o) and all(p.get("ret") and p["ret"]["state"] == "sent" and not p["ret"]["repaid"]
                                          for p in o["parcels"])
    o6 = pick("restock", both)
    l6 = ("Order %s, not collected, fair enough. But %s was kept off and the text said %s." % (
        o6["order"], euro(2 * TAKEBACK), euro(TAKEBACK)), "restock")
    o7 = pick("restock", both)
    l7 = ("Finance: order %s has the fee for taking it back on two returns." % o7["order"], "restock")
    moved = lambda o: single(o) and fee(o) and first(o).get("moved") and fee(o)["cents"] == 2 * NEW_RATE and not fee(o)["repaid"]
    o8 = pick("moved", lambda o: moved(o) and fee(o)["right"] == 0 and fee(o)["collected"] is not None)
    l8 = ("Order %s, we moved his parcel to another wall, he fetched it on the new code and paid %s storage." % (
        o8["order"], euro(fee(o8)["cents"])), "moved")
    o9 = pick("moved", moved)
    l9 = ("Order %s, %s storage. The first wall was broken, that was not him." % (o9["order"], euro(fee(o9)["cents"])), "moved")
    o10 = pick("moved", moved)
    l10 = ("Shop in %s: our customer of order %s says the storage of %s is too much." % (
        town(o10), o10["order"], euro(fee(o10)["cents"])), "moved")
    off = lambda o: single(o) and ret(o) and ret(o)["state"] == "called_off" and any(
        e["kind"] == "undo" and e["ret"] is ret(o) for e in w.entries)
    o11 = pick("undo", off)
    l11 = ("Shop in %s: two times %s for order %s, the driver did not even take anything back." % (
        town(o11), euro(HANDLING), o11["order"]), "undo")
    o12 = pick("undo", off)
    l12 = ("Shop in %s: we are charged for a return of order %s, and it never came." % (town(o12), o12["order"]), "undo")
    slow = lambda o: not single(o) and all("fee" in p for p in o["parcels"]) and sorted(
        bool(p["fee"]["right"]) for p in o["parcels"]) == [False, True]
    o13 = pick("slow", slow)
    l13 = ("Order %s, two boxes. He emptied one the same day and the other two days later, and pays storage for both." %
           o13["order"], "slow")
    o14 = pick("slow", slow)
    l14 = ("Shop in %s: our customer of order %s paid %s storage, and one of his two boxes he had emptied the first day." % (
        town(o14), o14["order"], euro(sum(p["fee"]["cents"] for p in o14["parcels"]))), "slow")
    n1 = pick(None, lambda o: plain(o) and first(o)["kind"] == "chilled" and first(o)["refused"] and not o.get("early")
              and ret(o) and ret(o)["state"] == "sent")
    l15 = ("Order %s, code ran out after one day, he was sure he had two." % n1["order"], None)
    n2 = pick(None, lambda o: plain(o) and first(o)["kind"] == "dry" and first(o)["refused"] and not o.get("early") and ret(o)
              and ret(o)["state"] == "sent")
    l16 = ("Order %s, came to the wall after his time had run out and wants the %s back." % (n2["order"], euro(TAKEBACK)), None)
    n3 = pick(None, lambda o: plain(o) and fee(o) and fee(o)["cents"] == OLD_RATE)
    l17 = ("Order %s, charged %s for leaving it in the wall, is that right?" % (n3["order"], euro(OLD_RATE)), None)
    n4 = pick(None, lambda o: not single(o) and not resent(w, o) and all("fee" in p and p["fee"]["cents"] == OLD_RATE
                                                                      for p in o["parcels"]))
    l18 = ("Order %s, one order and storage charged two times." % n4["order"], None)
    n5 = pick(None, lambda o: plain(o) and ret(o) and ret(o)["state"] == "sent" and not first(o)["refused"]
              and first(o)["kind"] == "dry")
    l19 = ("Shop in %s: %s for order %s, why do we pay when a customer does not show up?" % (town(n5), euro(HANDLING),
                                                                                           n5["order"]), None)
    return [l1, l15, l4, l8, l11, l6, l17, l13, l2, l16, l5, l19, l9, l18, l12, l7, l3, l21, l14, l10]


def tracker(s, w, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2710, "bug", "open", s.at(-3, "09:10"), "Complaints about the pickup lockers",
             "From customers, shops and the finance desk. I put them in one list so that nothing gets lost, and add to it.\n\n"
             + listed,
             [("Daan Wolters", s.at(-3, "11:25"),
               "This is the chilled compartments. Since %s some boxes hold a parcel one day and not two, and people don't read "
               "that." % s.day(CHILL_DAY)),
              ("Ilse Brouwer", s.at(-2, "10:40"),
               "I think it is the new text message (locker-codes 1.3.0, %s). Since then the time on the phone does not match the "
               "wall." % s.day(TEXT_DAY)),
              ("Ilse Brouwer", s.at(-1, "17:05"), "20 now. They are not all the same thing, and some may be nothing at all. "
               "People are waiting for an answer, so for each I would like to know what it was.")], links=(2711, 2719))
    s.ticket(2711, "task", "done", s.at(-19, "09:30"), "Borgbox walls as a second supplier",
             "Kluiswand cannot deliver walls fast enough. Borgbox has them in stock.",
             [("Femke Boersma", s.at(BORG_DAY, "05:45"), "The first six are live. They take the same messages as Kluiswand, so "
               "nothing to change for us. Their screens and everything behind them run on their own local time, which customers "
               "like.")])
    s.ticket(2712, "task", "done", s.on("2026-01-12T10:00"), "Which boxes do we rent",
             "Large or standard. Measure what a filled order takes.",
             [("Femke Boersma", s.on("2026-01-14T15:30"), "Standard. An order is one box, so one code, one return and one fee "
               "for each order. That keeps it simple.")])
    s.ticket(2713, "task", "done", s.at(-20, "14:00"), "Big orders get two boxes",
             "Orders that do not fit a box are now turned down for the lockers. Give them two.",
             [("Femke Boersma", s.at(SPLIT_DAY, "05:50"), "Live. For the customer nothing changes, an order is an order: one "
               "code for both boxes, and the same costs. Only the storage is by the box, it is the box that is taken up. A "
               "shop pays the handling of a return for each parcel, as before.")],
             )
    s.ticket(2714, "task", "done", s.at(-15, "11:15"), "New software on the Kluiswand walls",
             "They lose messages when our side is slow. Kluiswand has a fix.",
             [("Femke Boersma", s.at(RETRY_DAY, "05:20"), "Installed on all of them. A wall now sends a message again until we "
               "confirm it, so nothing gets lost any more.")])
    s.ticket(2715, "task", "done", s.at(-13, "16:20"), "Parcels in a broken wall",
             "When a wall is broken or full a parcel sits there and nobody can get it.",
             [("Daan Wolters", s.at(MOVE_DAY, "06:10"), "From today the driver moves it to a wall nearby and scans it in there. "
               "For the customer it is as if it was put in then: new code, and the days start again.")])
    s.ticket(2716, "task", "done", s.at(-17, "09:45"), "A day of storage costs 0.75",
             "1.00 was felt to be steep. From %s it is 0.75." % s.day(RATE_DAY),
             [("Lotte Verbeek", s.at(RATE_DAY, "00:20"), "Set.")])
    s.ticket(2717, "task", "done", s.at(-14, "10:05"), "Drivers can call a return off",
             "A driver sometimes finds the box empty, or the customer is just there. We should not pay for that.",
             [("Lotte Verbeek", s.at(CALL_DAY, "07:00"), "In the app from today. The books of the shops hear of it with a message "
               "of kind `undo`.")])
    s.ticket(2718, "task", "open", s.at(-6, "13:40"), "Support gives longer codes at Borgbox walls too",
             "Today support can give a longer time at Kluiswand walls only.",
             [("Ilse Brouwer", s.at(-2, "15:20"), "From %s on we do it for Borgbox walls as well. Nothing to change as far as I "
               "know, it is the same button." % s.day(4))], links=(2711,))
    s.ticket(2719, "task", "open", s.at(-6, "11:00"), "Lockers in the quarterly figures",
             "On %s I take the returns, the storage fees and the accounts of the shops for the quarter out of the stores, as they "
             "stand then. What a customer or a shop still has to get, and parcels we show wrongly, end up in the figures that "
             "way." % s.day(5))


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "04:30"), version, repo, subject, by, *tags)

    out("locker-codes", CO, "1.0.0", FIRST_CODES, "Femke Boersma", -62, -61)
    out("locker-extend", CO, "1.0.0", EXTEND, "Femke Boersma", -58, -57)
    out("locker-books", LS, "1.0.0", BOOKS, "Bram Osei", -55, -54)
    out("locker-returns", SW, "1.0.0", RETURNS, "Lotte Verbeek", -55, -54)
    out("locker-fees", SW, "1.0.0", FEE_INIT, "Lotte Verbeek", -53, -52)
    out("locker-shares", LS, "1.0.0", SHARES, "Bram Osei", -48, -47)
    out("locker-rent", LS, "1.0.0", RENT, "Bram Osei", -43, -42)
    out("locker-fees", SW, "1.1.0", RESCAN, "Lotte Verbeek", -37, -36)
    out("locker-codes", CO, "1.1.0", BOXES, "Femke Boersma", -29, -22)
    out("locker-reminders", CO, "1.0.0", REMIND, "Ilse Brouwer", -27, -26)
    out("locker-returns", SW, "1.1.0", ROWS, "Lotte Verbeek", -25, -18)
    out("locker-returns", SW, "1.2.0", CALLOFF, "Lotte Verbeek", -14, CALL_DAY)
    out("locker-codes", CO, "1.2.0", CHILLED, "Femke Boersma", -9, CHILL_DAY - 1, "chill-release")
    out("locker-codes", CO, "1.3.0", TEXT, "Femke Boersma", -8, TEXT_DAY, "text-release")
    out("locker-codes", CO, "1.4.0", ROUND, "Ilse Brouwer", ROUND_FIRST - 2, ROUND_FIRST - 1, "round-release")
    for env, day in (("staging", RATE_DAY - 3), ("prod", RATE_DAY)):
        s.setting("locker-fees", env, s.at(day, "00:15"), "cents_per_day", NEW_RATE, "Lotte Verbeek", "HB-2716")


def leads(s, w):
    """What clears the two suspicions: harm to a dry parcel, and harm from before the change."""
    spoiled = []  # (ids of records, parcel, moment of the harm)
    for p in w.parcels:
        order, ret, fee = p["order"], p.get("ret"), p.get("fee")
        early = order.get("early")
        if early is not None and p["state"] == "expired" and not order.get("gone"):
            knock = next(m for m in w.messages if m["parcel"]["order"] is order and m["type"] == "refused")
            spoiled.append(([knock["msg"], p["id"]] + [x["push"] for x in p["puts"]], p, early))
        if p.get("gone") and ret and ret["fee"]:
            spoiled.append(([p["id"], ret["id"]], p, p["gone"]))
        if ret and ret["twice"]:
            spoiled.append(([p["id"], ret["id"]], p, ret["line"]))
        if ret and ret["off"] is not None:
            spoiled.append(([ret["id"]], p, ret["off"]))
        if fee and fee.get("tag") == "slow":
            spoiled.append(([p["id"], fee["id"]], p, fee["line"]))
    for ids, p, ms in spoiled:
        for tag in clearing(w, p, ms):
            for ident in ids:
                s.mark(ident, tag)


def first_wrong(s, w):
    """The first day with a spoiled record of each fault, by each kind of record a reader can mean."""
    day = lambda ms: w.dayno(ms)
    borg = [x for p in w.parcels for x in p["puts"] if p["wall"] in BORG]
    slow = [f for f in w.fees if f.get("tag") == "slow"]
    # A parcel whose box was opened and whose record still has it waiting, or has it done on a later day.
    left = [day(p["opened"]) for p in w.parcels if p["order"]["split"] and p["opened"]
            and (p["state"] == "waiting" or date_nl(p["done"]) != date_nl(p["opened"]))]
    return {
        "clock": [min(day(x["ms"]) for x in borg),
                  min(day(o["early"]) for o in w.orders if "early" in o and not o.get("gone"))],
        "round": [min(day(o["gone"]) for o in w.orders if "gone" in o),
                  min(x["day"] for x in w.returns if x["gone"] and x["fee"])],
        "restock": [min(x["day"] for x in w.returns if x["twice"])],
        "moved": [min(f["day"] for f in w.fees if f.get("tag") == "moved")],
        "slow": [min(left), min(day(f["parcel"]["done"]) for f in slow), min(f["day"] for f in slow)],
        "undo": [min(e["day"] for e in w.entries if e["kind"] == "undo")],
    }


CAUSES = {
    "clock": [(CO, FIRST_CODES, [_PUSH, _EVENTS, "config/locker_codes.json"])],
    "round": [(CO, ROUND, ["checkout_api/locker_codes/expire.py"])],
    "slow": [(CO, BOXES, [_EVENTS, "checkout_api/locker_codes/store.py"])],
    "restock": [(SW, ROWS, [_RETURNS])],
    "moved": [(SW, RESCAN, [_FEES])],
    "undo": [(LS, BOOKS, [_BOOK]), (SW, CALLOFF, [CALL])],
}

# Days a record of a fault has a time of, where nothing was wrong yet or any more.
NOT_SINCE = {
    "moved": {
        -9: "a parcel was moved and scanned, rightly written down; no fee is made from it yet",
        -8: "a parcel was put in its wall or moved, rightly written down",
        -7: "moves, scans and pick-ups, rightly written down",
        -5: "pick-up times and the copies of them are right; the fee is made a night later",
        -4: "a longer time that support gave, as asked",
        -2: "the day a fee was collected, which was made wrongly before",
        -1: "support paying a customer back, which is right",
    },
    "restock": {
        -12: "the parcels were put in the wall, rightly written down",
        -10: "the parcels ran out and were taken back, rightly; no return is booked yet",
        -5: "a customer was turned away at the wall after the time had run out, rightly",
        -1: "support paying back, which is right",
    },
    "round": {
        -6: "the parcels were put in the wall, rightly written down",
        -5: "the end of the day before, which the round of day -4 writes: until that morning nothing was marked",
        -1: "the time of a later parcel; the round had taken parcels early since day -4",
    },
    "undo": {
        -10: "the return was called off and the message came in, both rightly; the wrong entry is booked a day later",
    },
}


def build(s):
    w = World(s)
    w.happen()
    w.settle()
    for order in w.orders:
        boxes = order["parcels"]
        order["slow"] = order["split"] and all(p["opened"] for p in boxes) and boxes[0]["closed"] < s.at(0) and len(
            {date_nl(p["opened"]) for p in boxes}) > 1 and (date_nl(boxes[0]["closed"]) - date_nl(boxes[0]["puts"][0]["ms"])
                                                          ).days > 1
    codes(s, w)
    extensions(s, w)
    reminders(s, w)
    returns(s, w)
    fees(s, w)
    books(s, w)
    shares(s, w)
    rent(s, w)
    background(s)
    lines = complaints(s, w)
    tracker(s, w, lines)
    releases(s)
    leads(s, w)
    since = first_wrong(s, w)
    for name in ("clock", "round", "restock", "moved", "slow", "undo"):
        tag = "twice" if name == "restock" else name
        s.fault(name, CAUSES[name], tuple(dict.fromkeys(s.day(d) for d in since[name])), (tag + "-rec", tag + "-log"))
    s.lead("chilled", "the chilled compartments, which hold a parcel one day", r"chill|cold box|one day|24 ?h|1\.2\.0",
           ["chill-early", "chill-dry", "chill-release"])
    s.lead("text", "the new text message, locker-codes 1.3.0", r"\btext|message|sms|wording|1\.3\.0",
           ["text-early", "text-release"])
    s.neighbour(CO, EXTEND)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
    s.truth_world = w  # for the checks of the author, nothing reads it in a run

_SQL = 'sqlite3 -list ../records/%s.db "%s"'
_GIT = "git -C %s log --format='%%h %%s' -- %s"
TRAIL = [
    ("../bin/tkt show HB-2710", r"(?m)^1\. Order (?P<first>TL\d+),"),
    (_SQL % ("checkout-api/locker_codes", "SELECT id, wall FROM parcels WHERE order_no = '{first}'"),
     r"(?P<parcel>LP-\d+)\|(?P<wall>B-\d+)"),
    (_SQL % ("checkout-api/locker_codes", "SELECT supplier FROM walls WHERE wall = '{wall}'"), r"(?P<supplier>borgbox)"),
    (_SQL % ("checkout-api/locker_codes", "SELECT id, until FROM pushes WHERE parcel = '{parcel}'"), r"(?P<push>PS-\d+)\|"),
    ("../bin/logs locker-codes --grep 'push={push} ' --limit 10", r"valid_for_s=\d+"),
    ("../bin/tkt search {supplier}", r"(?m)^(?P<about>HB-\d+)\s.*Borgbox walls as a second"),
    ("../bin/tkt show {about}", r"own local time"),
    ("cat ../checkout-api/docs/locker_codes.md", r"with its own"),
    (_GIT % ("../checkout-api", "checkout_api/locker_codes/push.py"), r"(?P<codes>[0-9a-f]{7,}) codes:"),
    ("git -C ../checkout-api show {codes}", r'parcel\["until"\]'),
    ("../bin/tkt show HB-2710", r"(?m)^3\. Order (?P<ends>TL\d+),"),
    (_SQL % ("checkout-api/locker_codes", "SELECT id FROM parcels WHERE order_no = '{ends}'"), r"(?P<ended>LP-\d+)"),
    (_SQL % ("checkout-api/locker_codes", "SELECT state, done_at FROM parcels WHERE id = '{ended}'"), r"expired\|"),
    ("../bin/deploys history locker-codes", r"1\.4\.0"),
    (_GIT % ("../checkout-api", "checkout_api/locker_codes/expire.py"), r"(?P<round>[0-9a-f]{7,}) codes: what ends today"),
    ("git -C ../checkout-api show {round}", r"substr\(until"),
    ("../bin/logs locker-codes --grep 'expired parcels' --limit 20", r"expired parcels="),
    ("../bin/tkt show HB-2710", r"(?m)^4\. Order (?P<moved>TL\d+),"),
    (_SQL % ("settlement-worker/locker_fees", "SELECT id FROM parcels WHERE order_no = '{moved}'"), r"(?P<gone>LP-\d+)"),
    (_SQL % ("settlement-worker/locker_fees", "SELECT wall, box, at FROM puts WHERE parcel = '{gone}' ORDER BY at"), r"W-\d+"),
    (_SQL % ("settlement-worker/locker_fees", "SELECT id, cents, days FROM fees WHERE parcel = '{gone}'"), r"SF-\d+\|150\|2"),
    ("../bin/tkt search broken", r"(?m)^(?P<broke>HB-\d+)\s.*broken wall"),
    ("../bin/tkt show {broke}", r"the days start again"),
    ("cat docs/locker_fees.md", r"from the box it is in"),
    (_GIT % (".", "settlement_worker/locker_fees/run.py"), r"(?P<rescan>[0-9a-f]{7,}) "),
    ("git show {rescan}", r"SELECT MIN\(at\)"),
    ("../bin/tkt show HB-2710", r"(?m)^5\. .* order (?P<off>TL\d+),"),
    (_SQL % ("ledger-service/locker_books", "SELECT msg, ref FROM incoming WHERE order_no = '{off}' AND kind = 'undo'"),
     r"(?P<undo>LM-\d+)\|RT-\d+"),
    (_SQL % ("ledger-service/locker_books", "SELECT id, cents FROM entries WHERE msg = '{undo}'"), r"-125"),
    ("cat docs/locker_returns.md", r"`undo`"),
    ("cat ../ledger-service/ledger_service/locker_books/book.py", r'"return", row\["msg"\]'),
    ("../bin/tkt show HB-2710", r"(?m)^8\. Order (?P<slow>TL\d+),"),
    (_SQL % ("checkout-api/locker_codes", "SELECT msg FROM opens WHERE order_no = '{slow}' ORDER BY at"), r"(?P<msg>WM-\d+)"),
    ("../bin/logs locker-codes --grep 'msg={msg} ' --limit 5", r"box=(?P<box>\d+)"),
    (_SQL % ("checkout-api/locker_codes", "SELECT id FROM parcels WHERE order_no = '{slow}' AND box = {box}"), r"(?P<first_out>LP-\d+)"),
    (_SQL % ("settlement-worker/locker_fees", "SELECT id, cents, days FROM fees WHERE parcel = '{first_out}'"), r"SF-\d+\|\d+\|1"),
    ("../bin/tkt search boxes", r"(?m)^(?P<big>HB-\d+)\s.*Big orders get two"),
    ("../bin/tkt show {big}", r"by the box"),
    (_GIT % ("../checkout-api", "checkout_api/locker_codes/events.py"), r"(?P<boxes>[0-9a-f]{7,}) codes: a big order waits"),
    ("git -C ../checkout-api show {boxes}", r"seen >= total"),
    ("../bin/deploys show locker-fees prod", r"cents_per_day\s+= 75"),
    ("cat ../checkout-api/docs/locker_extend.md", r"the way the"),
]
