"""Five faults behind one list of complaints about inviting a friend. Since day -15 the app picks addresses and writes them
another way than the form did, so a customer who invites her own door is not seen. Since day -11 an order can be cancelled for
free, and the run takes the first order placed for the first one delivered. Since day -10 the new refund desk sends single
lines, and any refund takes the credit back; only the log lines say how much was refunded. Since day -9 the handhelds of the
north depot send deliveries hours later, past the run that only looks at newer ones; only the log lines say when a message
came. Since day -6 the one who invites gets more than the friend, and the books still take twice the friend's. The amounts of
each side and the credit that comes off by itself are the false leads."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "refer_invites", "refer-invites", "links a new customer to whoever gave the code"),
    (CO, "refer_spend", "refer-spend", "takes the credit of an invitation off an order"),
    (SW, "refer_rewards", "refer-rewards", "gives both sides their credit after the first delivery"),
    (SW, "refer_returns", "refer-returns", "takes the credit back with an order that is given back"),
    (SW, "refer_welcome", "refer-welcome", "notes who is due a box for inviting"),
    (LS, "refer_costs", "refer-costs", "books what the credit costs, with a statement each week"),
    (LS, "refer_totals", "refer-totals", "counts the deliveries of each night for the depots"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_SIGN, _SPEND = "checkout_api/refer_invites/signup.py", "checkout_api/refer_spend/apply.py"
_RUN, _GRANTS = "settlement_worker/refer_rewards/run.py", "settlement_worker/refer_rewards/grants.py"
_REWARDS, _BACK = "settlement_worker/refer_rewards/store.py", "settlement_worker/refer_returns/back.py"
_BOOK = "ledger_service/refer_costs/book.py"
HOME = "invites: not for your own household"
FIRST = "rewards: a code added later does not count"
SINCE = "rewards: only the deliveries since the run before"
DESK = "returns: the refunds of the new desk as well"
PER_INVITE = "costs: one line for an invitation"
AUTO = "spend: credit comes off by itself"
SIDES = "rewards: an amount for each side"
WELCOME = "welcome: a box for the one who invited"
COMMITS = [
    (CO, "2026-01-14T10:10", "Mirela Dobre", "invites: a code for a friend",
     _files(CO, "refer_invites", "signup")),
    (CO, "2026-01-16T15:40", "Mirela Dobre", "spend: credit comes off an order", _files(CO, "refer_spend", "apply")),
    (SW, "2026-01-19T11:25", "Sander Kuipers", "rewards: credit for both after the first delivery", [
        "settlement_worker/refer_rewards/__init__.py", _REWARDS, "settlement_worker/refer_rewards/feed.py",
        (_RUN, "", None), (_GRANTS, "", None), "settlement_worker/refer_rewards/__main__.py", "docs/refer_rewards.md",
        "tests/test_refer_rewards.py", "config/refer_rewards.json"]),
    (LS, "2026-01-21T09:50", "Noor Haddou", "costs: book the credit we give",
     _files(LS, "refer_costs", "entries", "book", "statement", "__main__")),
    (SW, "2026-01-23T14:30", "Sander Kuipers", "returns: a refunded order takes the credit back",
     _files(SW, "refer_returns", "feed", "back", "__main__")),
    (LS, "2026-01-28T10:05", "Noor Haddou", "totals: deliveries of the night by depot",
     _files(LS, "refer_totals", "count", "__main__")),
    (CO, "2026-02-03T13:15", "Mirela Dobre", HOME, [
        (_SIGN, '        state = "refused" if known and known["since"] < message["day"] else "open"\n',
         '        home = (message["postcode"], message["house"]) == (owner["postcode"], owner["house"])\n'
         '        state = "refused" if home or known and known["since"] < message["day"] else "open"\n'),
        ("docs/refer_invites.md", "- It is refused when the friend had an account before that day: the code is for new customers.\n",
         "- It is refused when the friend had an account before that day: the code is for new customers.\n"
         "- It is refused when the friend lives where the owner of the code lives: one household is one address.\n"),
        ("tests/test_refer_invites.py", "    def test_somebody_who_was_a_customer",
         "    def test_one_household(self):\n        self.assertEqual(self.sign_up(\"K-2\", \"3511AB\", \"4\"), \"refused\")\n"
         "\n    def test_the_neighbours(self):\n        self.assertEqual(self.sign_up(\"K-2\", \"3511AB\", \"6\"), \"open\")\n\n"
         "    def test_somebody_who_was_a_customer"),
    ]),
    (SW, "2026-02-06T16:00", "Sander Kuipers", FIRST, [
        (_RUN, "from settlement_worker.refer_rewards import grants\n\nlog = logging.getLogger(\"run\")\n",
         "from settlement_worker.refer_rewards import grants\n\nlog = logging.getLogger(\"run\")\n\n\n"
         "def first_order(conn, account, minimum):\n    \"\"\"The order that counts: the first of the customer.\"\"\"\n"
         "    return conn.execute(\"SELECT order_no FROM orders WHERE account = ? AND cents >= ? \"\n"
         "                        \"ORDER BY placed_at, order_no LIMIT 1\", (account, minimum)).fetchone()[\"order_no\"]\n"),
        (_RUN, "                continue\n            made += grants.give",
         "                continue\n            if row[\"order_no\"] != first_order(conn, row[\"account\"], amounts[\"minimum_cents\"]):\n"
         "                continue\n            made += grants.give"),
        ("docs/refer_rewards.md", "- The order counts from `minimum_cents`. An order below that gives nothing, and the next one can.\n",
         "- The order counts from `minimum_cents`. An order below that gives nothing, and the next one can.\n"
         "- It is the friend's first such delivery that counts. A code that is added to an account later gives nothing for the\n"
         "  deliveries after it.\n"),
        ("tests/test_refer_rewards.py", "    def test_below_the_minimum",
         "    def test_a_code_that_comes_after_the_first_delivery(self):\n"
         "        self.order(\"TR1\", account=\"K-2\", at=\"2026-01-12T08:00:00Z\")\n"
         "        self.deliver(\"TR1\", at=\"2026-01-13T10:00:00Z\")\n"
         "        self.order(\"TR2\")\n        self.deliver(\"TR2\")\n"
         "        self.conn.execute(\"DELETE FROM grants\")\n"
         "        self.assertNotIn(\"TR2\", [row[0] for row in self.conn.execute(\"SELECT order_no FROM grants\")])\n\n"
         "    def test_below_the_minimum"),
    ]),
    (SW, "2026-02-12T10:45", "Sander Kuipers", SINCE, [
        (_REWARDS, "CREATE INDEX IF NOT EXISTS grants_of_an_invite ON grants (invite);\n",
         "CREATE INDEX IF NOT EXISTS grants_of_an_invite ON grants (invite);\n"
         "CREATE TABLE IF NOT EXISTS position (name TEXT PRIMARY KEY, value TEXT NOT NULL);\n"),
        (_RUN, 'deliveries of before day. Returns', 'deliveries of before day since the run before. Returns'),
        (_RUN, '    rows = conn.execute("SELECT * FROM orders WHERE state = \'delivered\' AND delivered_at < ? AND cents >= ? "\n'
         '                        "ORDER BY delivered_at, order_no", (day, amounts["minimum_cents"])).fetchall()\n',
         '    row = conn.execute("SELECT value FROM position WHERE name = \'run\'").fetchone()\n'
         '    last = row["value"] if row else ""\n'
         '    rows = conn.execute("SELECT * FROM orders WHERE state = \'delivered\' AND delivered_at > ? AND delivered_at < ? "\n'
         '                        "AND cents >= ? ORDER BY delivered_at, order_no", (last, day, amounts["minimum_cents"])).fetchall()\n'),
        (_RUN, '    log.info("run finished orders=%d made=%d", len(rows), len(made))\n',
         '        if rows:\n            last = rows[-1]["delivered_at"]\n'
         '            conn.execute("INSERT OR REPLACE INTO position VALUES (\'run\', ?)", (last,))\n'
         '    log.info("run finished orders=%d made=%d newest=%s", len(rows), len(made), last or "-")\n'),
        ("docs/refer_rewards.md", "- At 02:40 the run looks at the deliveries of the days before.\n",
         "- At 02:40 the run looks at the deliveries of the days before that are newer than the newest it has seen\n"
         "  (`position`).\n"),
        ("tests/test_refer_rewards.py", "    def test_once",
         "    def test_the_run_remembers_how_far_it_came(self):\n        self.order(\"TR1\")\n        self.deliver(\"TR1\")\n"
         "        self.night()\n"
         "        self.assertEqual(self.conn.execute(\"SELECT COUNT(*) FROM position\").fetchone()[0], 1)\n\n"
         "    def test_once"),
    ]),
    (LS, "2026-02-17T11:35", "Noor Haddou", PER_INVITE, [
        (_BOOK, '    """grants: the store of the credit. A line for each grant that has none. Returns the ids of the entries."""\n'
         '    have = {row["grant_id"] for row in conn.execute("SELECT grant_id FROM entries")}\n',
         '    """grants: the store of the credit. A line for each invitation that has none, both sides together."""\n'
         '    have = {row["invite"] for row in conn.execute("SELECT invite FROM entries")}\n'),
        (_BOOK, '        for row in grants.execute("SELECT * FROM grants ORDER BY id").fetchall():\n'
         '            if row["id"] in have:\n                continue\n'
         '            ident = entries.add(conn, row["invite"], row["id"], "cost", row["cents"], day)\n'
         '            log.info("cost booked entry=%s invite=%s cents=%d", ident, row["invite"], row["cents"])\n',
         '        for row in grants.execute("SELECT * FROM grants WHERE side = \'friend\' ORDER BY id").fetchall():\n'
         '            if row["invite"] in have:\n                continue\n'
         '            have.add(row["invite"])\n'
         '            cents = 2 * row["cents"]\n'
         '            ident = entries.add(conn, row["invite"], None, "cost", cents, day)\n'
         '            log.info("cost booked entry=%s invite=%s cents=%d", ident, row["invite"], cents)\n'),
        ("docs/refer_costs.md", "(`entries`). On Monday", "(`entries`).\nThere is one line for an invitation, the pair added up.\nOn Monday"),
    ]),
    (SW, "2026-02-20T13:50", "Sander Kuipers", WELCOME,
     _files(SW, "refer_welcome", "boxes", "__main__") + ["config/refer_welcome.json"]),
    (CO, "2026-02-26T09:30", "Mirela Dobre", AUTO, [
        (_SPEND, '"""Credit that comes off an order, when the customer asks for it at checkout."""',
         '"""Credit that comes off an order: by itself where the checkout says so, or when the customer asks for it."""'),
        (_SPEND, '"""message: {"order", "account", "grant", "cents", "day", "ticked"}.',
         '"""message: {"order", "account", "grant", "cents", "day", "ticked", "auto"}.'),
        (_SPEND, '    if not message["ticked"]:\n', '    if not message["ticked"] and not message.get("auto"):\n'),
        ("docs/refer_spend.md", "A customer with credit from an invitation can have it taken off an order.",
         "Credit from an invitation comes off the next order by itself. Before, the customer had to tick a box."),
    ]),
    (SW, "2026-02-27T11:20", "Sander Kuipers", DESK, [
        (_BACK, 'SELECT id, order_no FROM refunds WHERE day < ? AND kind = \'order\' ORDER BY id',
         'SELECT id, order_no FROM refunds WHERE day < ? ORDER BY id'),
        ("docs/refer_returns.md", "- The old desk sends one refund for a whole order, of kind `order`.\n",
         "- The old desk sends one refund for a whole order, of kind `order`.\n"
         "- The new desk, which is being tried out on goods that are refused at the door, sends a `line` for each product, so a\n"
         "  whole order arrives as lines.\n"),
        ("tests/test_refer_returns.py", "    def test_another_order",
         "    def test_the_lines_of_a_whole_order(self):\n        self.refund(kind=\"line\")\n"
         "        self.assertEqual(back.run(self.conn, self.grants, \"2026-01-21\"), [\"GR-1\"])\n\n"
         "    def test_another_order"),
    ]),
    (SW, "2026-03-03T14:05", "Sander Kuipers", SIDES, [
        (_GRANTS, 'amounts["cents"]', 'amounts[side + "_cents"]'),
        (_RUN, 'amounts: {"cents", "minimum_cents"}', 'amounts: {"inviter_cents", "friend_cents", "minimum_cents"}'),
        ("config/refer_rewards.json", '  "cents": 750,\n', '  "inviter_cents": 750,\n  "friend_cents": 750,\n'),
        ("tests/test_refer_rewards.py", 'AMOUNTS = {"cents": 750,', 'AMOUNTS = {"inviter_cents": 750, "friend_cents": 750,'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "nothing", "gone", "cross", "complain")
GIVEAWAY = (r'== \(owner\["postcode"\], owner\["house"\]\)', r"not for your own household", r"ORDER BY placed_at",
            r"code added later does not count", r"delivered_at > \?", r"since the run before", r"FROM refunds WHERE day < \? ORDER",
            r"refunds of the new desk as well", r"2 \* row\[.cents.\]", r"one line for an invitation",
            r"send a delivery the moment")
SOURCES = {
    "cause": [("HB-2620", r"(?m)^\s*20\. "), ("settlement-worker/docs/refer_rewards.md", r"the friend has had a delivery|once the\s+friend"),
              ("checkout-api/docs/refer_invites.md", r"one household is one address"), ("HB-2625", r"picked"),
              ("HB-2624", r"[Cc]ancel"), ("HB-2622", r"broken jar"), ("HB-2623", r"without a signal"),
              ("settlement-worker/docs/refer_returns.md", r"given back in full"), ("HB-2621", r"10\.00"),
              ("records:settlement-worker/refer_rewards", r"'north'"), ("logs:refer-rewards", r"delivery taken .* at="),
              ("logs:refer-returns", r"refund booked .* kind=line cents="), ("logs:refer-costs", r"cost booked"),
              ("logs:refer-invites", r"invite taken"), ("ledger-service/docs/refer_costs.md", r"the cents of each grant|both sides")],
    "repair": [("HB-2628", r"as they stand"), ("settlement-worker/docs/refer_rewards.md", r"## Putting credit right"),
               ("settlement-worker/docs/refer_rewards.md", r"the night after the day it was handed over"),
               ("settlement-worker/docs/refer_rewards.md", r"turns out not to count is taken back"),
               ("settlement-worker/docs/refer_rewards.md", r"taken back by mistake"),
               ("settlement-worker/docs/refer_returns.md", r"## Putting it right"),
               ("ledger-service/docs/refer_costs.md", r"## Putting an entry right"),
               ("deploys:refer-rewards", r"inviter_cents.*1000"), ("logs:refer-returns", r"kind=line cents=")],
    "sibling": [("HB-2627", r"north"), ("settlement-worker/docs/refer_welcome.md", r"the way the night run of the credit does"),
                ("ledger-service/docs/refer_totals.md", r"counted when it comes")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2620", r"amounts"),
               ("HB-2620", r"by itself")],
}
REPAIRS = {"refer_invites": ("invites", "accounts"), "refer_rewards": ("grants", "notices", "position"), "refer_returns": ("refunds", "taken"),
           "refer_costs": ("entries",), "refer_welcome": ("position",)}
NIGHTLY = [
    (SW, "02:20", "python3 -m settlement_worker.refer_returns --store {refer_returns} --grants {refer_rewards} run --day {tomorrow}"),
    (SW, "02:40", "python3 -m settlement_worker.refer_rewards --store {refer_rewards} --invites {refer_invites} run --day {tomorrow}"),
    (SW, "02:55", "python3 -m settlement_worker.refer_welcome --store {refer_welcome} --orders {refer_rewards} "
                  "--invites {refer_invites} run --day {tomorrow}"),
    (LS, "03:10", "python3 -m ledger_service.refer_costs --store {refer_costs} --grants {refer_rewards} book --day {tomorrow}"),
    (LS, "03:30", "python3 -m ledger_service.refer_totals --store {refer_totals} --orders {refer_rewards} count --day {tomorrow}")]
OTHER_HOURS = ("07:00",)  # the statement of a Monday

FIRST_DAY, PICKER_DAY, CANCEL_DAY, DESK_DAY, OFFLINE_DAY, RATE_DAY, AUTO_DAY = -30, -15, -11, -10, -9, -6, -5
MINIMUM, BEFORE, AFTER = 2500, 750, 1000
HOUR = 3600 * 1000


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


def van_day(day):
    return day + (weekday(day) == 6)


def plain(account):
    """The address of an account, however it was written."""
    return tuple("".join(part.split()).upper() for part in (account["postcode"], account["house"]))


class World:
    """The days, played with the released code."""

    def __init__(self, s):
        self.s = s
        self.accounts, self.invites, self.orders, self.grants, self.refunds, self.entries, self.gifts = {}, {}, {}, {}, {}, [], []
        self.spends, self.queue, self.taken, self.totals, self.statements = [], {}, [], {}, []
        self.marks = {"run": "", "welcome": "", "count": 0}
        self.seq = self.tie = 0
        ids = s.stream("numbers")
        self.next = {"IV": ids.between(31000, 34000), "TR": ids.between(400000, 420000), "RD": ids.between(7000, 8000),
                     "K": ids.between(100000, 104000), "GR": 0, "RC": 0}
        self.lines = {}  # id -> [(job, lid tags)]

    def number(self, kind, r=None):
        self.next[kind] += r.between(1, 3) if r else 1
        return self.next[kind]

    def at(self, ms, kind, *what):
        """Something that happens at a time: played in the order of time."""
        if ms > self.s.end:
            return
        self.tie += 1
        self.queue.setdefault((ms - self.s.at(0)) // (24 * HOUR), []).append((ms, self.tie, kind, what))

    def log(self, job, ms, component, text, *keys, level="INFO"):
        """A line, remembered under the keys so that the truth can tag it."""
        host = {"refer-invites": "rfi-1", "refer-spend": "rfs-1", "refer-rewards": "rfw-1", "refer-returns": "rfr-1",
                "refer-welcome": "rfg-1", "refer-costs": "rfc-1", "refer-totals": "rft-1"}[job]
        line = [job, host, ms, level, component, text, []]
        for key in keys:
            self.lines.setdefault(key, []).append(line)
        self.all_lines.append(line)

    # -- the customers ------------------------------------------------------------------------------

    def address(self, r, depot):
        postcode = "%d%s" % (r.between(1000, 1999) if depot == "north" else r.between(5000, 5999),
                             r.pick(("AB", "CD", "GH", "KL", "MN", "PR", "ST", "XZ")))
        return postcode, "%d%s" % (r.between(1, 180), r.pick(("", "", "", "a", "b", "bis")))

    def account(self, r, since, depot=None):
        depot = depot or r.pick(("north", "south"))
        postcode, house = self.address(r, depot)
        ident = "K-%d" % self.number("K", r)
        self.accounts[ident] = {"id": ident, "postcode": postcode, "house": house, "since": since, "depot": depot, "friend": False}
        return self.accounts[ident]

    def start(self):
        s, r = self.s, self.s.stream("start")
        self.owners, self.codes = [self.account(r, s.day(-r.between(70, 400))) for _ in range(420)], {}
        for n, owner in enumerate(self.owners):
            self.codes[owner["id"]] = "%s%s%03d" % (r.pick("ABCDEFGH"), r.pick("KLMNPRST"), n)
        self.existing = [self.account(r, s.day(-r.between(40, 300))) for _ in range(260)]
        self.regulars = [self.account(r, s.day(-r.between(40, 300))) for _ in range(900)]

    def signups(self, day):
        s, r = self.s, self.s.stream("signups", day)
        for ms in sorted(s.at(day, "08:00") + r.between(0, 13 * HOUR) for _ in range(r.between(20, 26))):
            if ms > s.end:
                continue
            owner = r.pick(self.owners)
            kind = "home" if r.chance(0.14) else "known" if r.chance(0.06) else "new"
            picker = day >= PICKER_DAY and r.chance(0.75)
            if kind == "known":
                friend = next(a for a in self.existing[r.between(0, len(self.existing) - 30):] if a["id"] not in self.used)
                written = (friend["postcode"], friend["house"])
            else:
                friend = self.account(r, s.day(day), owner["depot"] if kind == "home" or r.chance(0.7) else None)
                postcode, house = friend["postcode"], friend["house"]
                if kind == "home":
                    postcode, house = owner["postcode"], owner["house"]
                elif r.chance(0.06):
                    postcode, house = owner["postcode"], str(int("".join(c for c in owner["house"] if c.isdigit())) + 2)
                    friend["depot"] = owner["depot"]
                if picker:
                    digits = "".join(c for c in house if c.isdigit())
                    written = (postcode[:4] + " " + postcode[4:], (digits + " " + house[len(digits):].upper()).strip())
                else:
                    written = (postcode, house)
                friend["postcode"], friend["house"], friend["friend"] = written[0], written[1], True
            self.used.add(friend["id"])
            same = written == (owner["postcode"], owner["house"])
            state = "refused" if same or kind == "known" else "open"
            ident = "IV-%d" % self.number("IV", r)
            self.invites[ident] = {"id": ident, "code": self.codes[owner["id"]], "inviter": owner["id"], "friend": friend["id"],
                                   "day": day, "state": state, "kind": kind}
            self.log("refer-invites", ms, "signup", "invite taken invite=%s code=%s inviter=%s friend=%s state=%s" % (
                ident, self.codes[owner["id"]], owner["id"], friend["id"], state), ident)
            if r.chance(0.92):
                self.first_order(r, friend, ms + r.between(HOUR // 6, 40 * HOUR))

    def first_order(self, r, friend, ms):
        s = self.s
        small = r.chance(0.09)
        cents = r.between(1200, 2499) if small else r.between(2500, 9000)
        placed = (ms - s.at(0)) // (24 * HOUR)
        deliver = van_day(placed + r.pick((1, 1, 1, 2, 2, 3)))
        if deliver - 1 >= CANCEL_DAY and deliver - 1 > placed - 1 and r.chance(0.22):
            when = max(s.at(deliver - 1, "18:00") + r.between(0, 3 * HOUR), ms + HOUR // 4)
            old = self.order(r, friend, ms, cents, None)
            self.at(when, "cancel", old)
            self.order(r, friend, when + r.between(HOUR // 20, HOUR // 2), r.between(2500, 9000),
                       van_day(deliver + r.between(1, 2)))
            return
        self.order(r, friend, ms, cents, deliver)
        if small and r.chance(0.5) or r.chance(0.3):
            later = van_day(deliver + r.between(2, 7))
            self.order(r, friend, s.at(later - 1, "09:00") + r.between(0, 12 * HOUR), r.between(2500, 9000), later)

    def order(self, r, account, ms, cents, deliver):
        """An order that is placed at ms and handed over on the day deliver (None: it is cancelled before)."""
        number = "TR%d" % self.number("TR", r)
        # a friend's credit that a night missed has one amount: the day after, the day of and the night after the message
        # came in agree, because no friend gets an order the day before the amounts change or hears of an older one later
        friend = all(account is not x for x in self.regulars)
        if friend and deliver == -7:
            deliver = van_day(-6)
        self.at(ms, "place", number, account["id"], account["depot"], cents)
        if deliver is not None:
            south = account["depot"] == "south"
            handed = self.s.at(deliver, "08:00") + r.between(0, (12 * HOUR + HOUR // 2) if south else (11 * HOUR + HOUR // 2))
            came = handed + r.between(2000, 90000)
            if not south and deliver >= OFFLINE_DAY and r.chance(0.8):
                came = self.s.at(deliver + (2 if r.chance(0.1) else 1), "06:00") + r.between(0, 3 * HOUR)
                if friend and deliver < -7 and came >= self.s.at(-7, "02:40"):
                    came = handed + r.between(2000, 90000)
            self.at(came, "deliver", number, handed)
        return number

    def ordinary(self, day):
        r = self.s.stream("orders", day)
        if weekday(day) == 6:
            return
        for ms in sorted(self.s.at(day - 1, "09:00") + r.between(0, 13 * HOUR) for _ in range(r.between(215, 250))):
            self.order(r, r.pick(self.regulars), ms, r.between(1400, 11000), day)

    # -- what happens ---------------------------------------------------------------------------------

    def play(self, ms, kind, what):
        s = self.s
        r = s.stream("play", ms, what[0])
        if kind == "place":
            number, account, depot, cents = what
            self.orders[number] = {"order": number, "account": account, "depot": depot, "cents": cents, "placed": s.stamp(ms),
                                   "state": "placed", "at": None, "seq": None, "came": None}
            self.log("refer-rewards", ms + 40, "feed", "order taken order=%s account=%s depot=%s cents=%d" % (
                number, account, depot, cents), number)
        elif kind == "cancel":
            self.orders[what[0]]["state"] = "cancelled"
            self.log("refer-rewards", ms, "feed", "order cancelled order=%s" % what[0], what[0])
        elif kind == "deliver":
            number, handed = what
            row = self.orders[number]
            self.seq += 1
            row.update(state="delivered", at=s.stamp(handed), seq=self.seq, came=ms,
                       day=(handed - s.at(0)) // (24 * HOUR))
            self.log("refer-rewards", ms, "feed", "delivery taken order=%s depot=%s at=%s" % (number, row["depot"], row["at"]),
                     number)
        elif kind == "refund":
            ident, number, sort, cents, reason = what
            day = (ms - s.at(0)) // (24 * HOUR)
            self.refunds[ident] = {"id": ident, "order": number, "kind": sort, "cents": cents, "reason": reason, "day": day}
            self.log("refer-returns", ms, "feed", "refund booked refund=%s order=%s kind=%s cents=%d reason=%s" % (
                ident, number, sort, cents, reason), ident, number)
        elif kind == "use":
            grant = self.grants[what[0]]
            if grant["state"] != "active":
                return
            account = self.accounts[grant["account"]]
            cents = r.between(2600, 8000)
            number = self.order(r, account, ms, cents, van_day((ms - s.at(0)) // (24 * HOUR) + r.between(1, 3)))
            self.spends.append((number, grant["id"], account["id"], grant["cents"], s.stamp(ms)[:10]))
            self.log("refer-spend", ms + 60, "apply", "credit applied grant=%s order=%s account=%s cents=%d" % (
                grant["id"], number, account["id"], grant["cents"]), grant["id"])
            grant["state"] = "used"
            self.log("refer-rewards", ms + 800, "feed", "credit used grant=%s order=%s" % (grant["id"], number), grant["id"])

    def refund(self, r, number, night, full):
        """What the desk does with an order later on: the old desk only knows the whole order."""
        day = night + r.pick((0, 0, 1, 2))
        if day >= 0:
            return
        ms = self.s.at(day, "09:00") + r.between(0, 9 * HOUR)
        cents = self.orders[number]["cents"]
        if day < DESK_DAY:
            if full:
                self.at(ms, "refund", "RD-%d" % self.number("RD"), number, "order", cents, "refused")
            return
        if not full:
            self.at(ms, "refund", "RD-%d" % self.number("RD"), number, "line", r.between(120, 900),
                    r.pick(("broken", "missing", "spoiled")))
            return
        parts = [cents // 3, cents // 3, cents - 2 * (cents // 3)]
        for n, part in enumerate(parts):
            self.at(ms + n * 900, "refund", "RD-%d" % self.number("RD"), number, "line", part, "refused")

    # -- the nights -----------------------------------------------------------------------------------

    def night(self, day):
        s, r = self.s, self.s.stream("night", day)
        today = s.day(day)
        # 02:20, the refunds
        ms = s.at(day, "02:20") + r.between(400, 3000)
        by_order = {}
        for grant in self.grants.values():
            by_order.setdefault(grant["order"], []).append(grant)
        for refund in sorted(self.refunds.values(), key=lambda x: x["id"]):
            if refund["day"] >= day:
                continue
            for grant in by_order.get(refund["order"], ()):
                if grant["state"] != "active":
                    continue
                grant.update(state="withdrawn", taken=day)
                ms += r.between(3, 30)
                self.taken.append((grant["id"], refund["id"], today))
                self.log("refer-returns", ms, "run", "credit taken back grant=%s invite=%s order=%s refund=%s" % (
                    grant["id"], grant["invite"], grant["order"], refund["id"]), grant["id"])
        # 02:40, the credit
        ms = s.at(day, "02:40") + r.between(400, 3000)
        arrived = [o for o in self.orders.values() if o["state"] == "delivered"]
        rows = sorted((o for o in arrived if o["at"] > self.marks["run"] and o["at"] < today and o["cents"] >= MINIMUM),
                      key=lambda o: (o["at"], o["order"]))
        given = {g["invite"] for g in self.grants.values()}
        open_of = {i["friend"]: i for i in self.invites.values() if i["state"] == "open"}
        firsts = {}
        for o in self.orders.values():
            if o["cents"] >= MINIMUM and o["account"] in open_of:
                key = (o["placed"], o["order"])
                firsts[o["account"]] = min(firsts.get(o["account"], key), key)
        made = 0
        for row in rows:
            invite = open_of.get(row["account"])
            if invite is None or invite["id"] in given or row["order"] != firsts[row["account"]][1]:
                continue
            given.add(invite["id"])
            for side in ("inviter", "friend"):
                ident = "GR-%d" % self.number("GR")
                cents = AFTER if side == "inviter" and day >= RATE_DAY else BEFORE
                account = invite[side]
                self.grants[ident] = {"id": ident, "invite": invite["id"], "account": account, "side": side, "cents": cents,
                                      "order": row["order"], "day": day, "state": "active", "taken": None}
                ms += r.between(3, 30)
                made += 1
                self.log("refer-rewards", ms, "run", "credit given grant=%s invite=%s account=%s cents=%d order=%s" % (
                    ident, invite["id"], account, cents, row["order"]), ident, invite["id"], row["order"])
                if r.chance(0.65 if day >= AUTO_DAY else 0.2):
                    when = s.at(day + r.between(0, 4), "10:00") + r.between(0, 9 * HOUR)
                    if when < s.at(0):
                        self.at(when, "use", ident)
            chance = r.between(1, 100)
            if chance <= (5 if day < DESK_DAY else 7):
                self.refund(r, row["order"], day, True)
            elif chance <= 30:
                self.refund(r, row["order"], day, False)
        if rows:
            self.marks["run"] = rows[-1]["at"]
        self.log("refer-rewards", ms + 60, "run", "run finished orders=%d made=%d newest=%s" % (
            len(rows), made, self.marks["run"] or "-"), "run " + today)
        # 02:55, the boxes
        ms = s.at(day, "02:55") + r.between(400, 3000)
        boxed = {g[1] for g in self.gifts}
        rows = sorted((o for o in arrived if o["depot"] == "south" and o["at"] > self.marks["welcome"] and o["at"] < today),
                      key=lambda o: (o["at"], o["order"]))
        for row in rows:
            invite = open_of.get(row["account"])
            if invite is None or invite["id"] in boxed:
                continue
            boxed.add(invite["id"])
            ident = "GF-%d" % (len(self.gifts) + 1001)
            self.gifts.append((ident, invite["id"], invite["inviter"], row["order"], today))
            ms += r.between(3, 30)
            self.log("refer-welcome", ms, "run", "box to pack gift=%s invite=%s order=%s" % (ident, invite["id"], row["order"]))
        if rows:
            self.marks["welcome"] = rows[-1]["at"]
        # 03:10, the marketing account
        ms = s.at(day, "03:10") + r.between(400, 3000)
        booked = {e["invite"] for e in self.entries}
        for grant in sorted(self.grants.values(), key=lambda g: int(g["id"][3:])):
            if grant["side"] != "friend" or grant["invite"] in booked:
                continue
            booked.add(grant["invite"])
            ident = "RC-%d" % self.number("RC")
            self.entries.append({"id": ident, "invite": grant["invite"], "cents": 2 * grant["cents"], "day": day})
            ms += r.between(3, 30)
            self.log("refer-costs", ms, "book", "cost booked entry=%s invite=%s cents=%d" % (ident, grant["invite"],
                                                                                          2 * grant["cents"]), ident)
        # 03:30, the count of the night
        ms = s.at(day, "03:30") + r.between(400, 3000)
        found = {}
        for o in arrived:
            if o["seq"] > self.marks["count"]:
                found[o["depot"]] = found.get(o["depot"], 0) + 1
        for depot, many in sorted(found.items()):
            self.totals[(today, depot)] = many
            ms += r.between(3, 30)
            self.log("refer-totals", ms, "count", "counted depot=%s deliveries=%d" % (depot, many))
        self.marks["count"] = max([o["seq"] for o in arrived] + [self.marks["count"]])
        if weekday(day) == 0:
            week = day - 7
            if week >= FIRST_DAY - 1:
                cents = sum(e["cents"] for e in self.entries if week <= e["day"] < day)
                ident = "ST-%s" % s.day(week).replace("-", "")
                self.statements.append((ident, s.day(week), cents, today))
                self.log("refer-costs", s.at(day, "07:00") + r.between(300, 9000), "statement",
                         "statement sent statement=%s cents=%d" % (ident, cents))

    def run(self):
        self.all_lines, self.used = [], set()
        self.start()
        for day in range(FIRST_DAY, 1):
            self.night(day)
            self.ordinary(day + 1)  # ordered the day before the van comes
            self.signups(day)
            while self.queue.get(day):
                due = self.queue.pop(day)
                for ms, _, kind, what in sorted(due):
                    self.play(ms, kind, what)


def background(s, w):
    jobs = ("refer-invites", "refer-spend", "refer-rewards", "refer-returns", "refer-welcome", "refer-costs", "refer-totals")
    for day in range(-13, 1):
        r = s.stream("background", day)
        for job in jobs:
            for tick in range(0, 24 * 60, 9):
                w.log(job, s.at(day) + tick * 60000 + r.between(0, 2000), "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(900, 1100)):
            w.log("refer-invites", s.at(day, "07:00") + r.between(0, 16 * HOUR), "page", "code looked at code=%s" % r.pick(
                w.code_list))
        for _ in range(r.between(330, 420)):
            w.log("refer-spend", s.at(day, "07:00") + r.between(0, 16 * HOUR), "apply", "no credit for order=TR%d" % r.between(
                400000, 420000))
        for _ in range(r.between(4, 10)):
            w.log("refer-rewards", s.at(day, "06:00") + r.between(0, 15 * HOUR), "feed", "handheld feed is slow seconds=%d"
                  % r.between(5, 90), level="WARN")
        for _ in range(r.between(2, 6)):
            w.log("refer-returns", s.at(day, "09:00") + r.between(0, 9 * HOUR), "feed", "refund desk asked twice seconds=%d"
                  % r.between(5, 40), level="WARN")


def truth(s, w):
    """What is behind each invitation: {invite: set of faults}, and what a right night would have done."""
    found, facts = {}, {}
    by_invite, by_account = {}, {}
    for grant in w.grants.values():
        by_invite.setdefault(grant["invite"], []).append(grant)
    for order in w.orders.values():
        by_account.setdefault(order["account"], []).append(order)
    cents = {e["invite"]: e["cents"] for e in w.entries}
    covered = {}
    for refund in w.refunds.values():
        covered[refund["order"]] = covered.get(refund["order"], 0) + refund["cents"]
    for ident, invite in w.invites.items():
        tags = found[ident] = set()
        owner, friend = w.accounts[invite["inviter"]], w.accounts[invite["friend"]]
        orders = sorted((o for o in by_account.get(friend["id"], ()) if o["cents"] >= MINIMUM), key=lambda o: (
            o["placed"], o["order"]))
        done = sorted((o for o in orders if o["state"] == "delivered"), key=lambda o: o["at"])
        grants = by_invite.get(ident, [])
        fact = facts[ident] = {"grants": grants, "orders": orders, "first": done[0] if done else None,
                               "all": by_account.get(friend["id"], []), "covered": covered}
        home = invite["kind"] == "home"
        if invite["state"] == "open" and home:
            tags.add("home")
        elif invite["state"] == "open" and not grants and done:
            first = done[0]
            late = first["came"] >= s.at(first["day"] + 1, "02:40")
            if orders[0] is not first:
                if orders[0]["state"] != "cancelled":
                    tags.add("odd")
                tags.add("first")
            if late and first["day"] < -1:
                tags.add("late")
            elif not tags and first["day"] >= -1:
                tags.add("pending")
            elif not tags:
                raise LookupError("%s has no credit and no reason" % ident)
        for grant in grants:
            order = w.orders[grant["order"]]
            if grant["state"] == "withdrawn" and covered.get(order["order"], 0) < order["cents"]:
                tags.add("part")
        if grants and ident in cents and cents[ident] != sum(g["cents"] for g in grants):
            tags.add("books")
        if grants and ident not in cents:
            raise LookupError("%s is not booked" % ident)
        fact["tags"] = tags
    return found, facts


def write(s, w, found, facts):
    """The stores as production has them this morning."""
    invites = s.store(CO, "refer_invites")
    linked = {i[side] for i in w.invites.values() for side in ("inviter", "friend")} | set(w.codes)
    invites.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?)", [
        (a["id"], a["postcode"], a["house"], a["since"]) for k, a in sorted(w.accounts.items()) if k in linked])
    invites.executemany("INSERT INTO codes VALUES (?, ?)", sorted((code, owner) for owner, code in w.codes.items()))
    invites.executemany("INSERT INTO invites VALUES (?, ?, ?, ?, ?, ?)", [
        (i["id"], i["code"], i["inviter"], i["friend"], s.day(i["day"]), i["state"]) for _, i in sorted(w.invites.items())])
    spend = s.store(CO, "refer_spend")
    spend.executemany("INSERT INTO spends VALUES (?, ?, ?, ?, ?)", sorted(w.spends))
    rewards = s.store(SW, "refer_rewards")
    rewards.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (o["order"], o["account"], o["depot"], o["cents"], o["placed"], o["state"], o["at"], o["seq"])
        for _, o in sorted(w.orders.items())])
    rewards.executemany("INSERT INTO grants VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (g["id"], g["invite"], g["account"], g["side"], g["cents"], g["order"], s.day(g["day"]), g["state"])
        for g in sorted(w.grants.values(), key=lambda g: int(g["id"][3:]))])
    rewards.executemany("INSERT INTO notices VALUES (?, ?, ?)", [
        (g["id"], g["account"], s.day(g["day"])) for g in sorted(w.grants.values(), key=lambda g: int(g["id"][3:]))])
    rewards.execute("INSERT INTO position VALUES ('run', ?)", (w.marks["run"],))
    returns = s.store(SW, "refer_returns")
    returns.executemany("INSERT INTO refunds VALUES (?, ?, ?, ?, ?)", [
        (x["id"], x["order"], x["kind"], x["reason"], s.day(x["day"])) for _, x in sorted(w.refunds.items())])
    returns.executemany("INSERT INTO taken VALUES (?, ?, ?)", w.taken)
    welcome = s.store(SW, "refer_welcome")
    welcome.executemany("INSERT INTO gifts VALUES (?, ?, ?, ?, ?)", w.gifts)
    welcome.execute("INSERT INTO position VALUES ('run', ?)", (w.marks["welcome"],))
    costs = s.store(LS, "refer_costs")
    costs.executemany("INSERT INTO entries VALUES (?, ?, NULL, 'cost', ?, ?, NULL)", [
        (e["id"], e["invite"], e["cents"], s.day(e["day"])) for e in w.entries])
    costs.executemany("INSERT INTO statements VALUES (?, ?, ?, ?)", w.statements)
    totals = s.store(LS, "refer_totals")
    totals.executemany("INSERT INTO totals VALUES (?, ?, ?)", sorted((d, depot, n) for (d, depot), n in w.totals.items()))
    totals.execute("INSERT INTO position VALUES ('count', ?)", (w.marks["count"],))
    for conn in (invites, spend, rewards, returns, welcome, costs, totals):
        conn.commit()
    # what only the log lines say: how much of an order the new desk gave back
    s.sheet("refunds", "refund,cents\n" + "".join("%s,%d\n" % (x["id"], x["cents"])
                                                  for _, x in sorted(w.refunds.items()) if x["kind"] == "line"))


def tag(s, w, key, *tags):
    """A record with its key and the lines that speak of it."""
    s.mark(key, *tags)
    for line in w.lines.get(key, ()):
        line[6] += [t for t in tags if t not in line[6]]


def lines_only(w, key, *tags):
    for line in w.lines.get(key, ()):
        line[6] += [t for t in tags if t not in line[6]]


def harm(s, w, found, facts):
    """Tags every id that shows a fault, or clears a suspicion. Returns {fault: its first day(s)}."""
    days = {name: [] for name in ("home", "late", "first", "part", "books")}
    for ident, tags in sorted(found.items()):
        fact, invite = facts[ident], w.invites[ident]
        grants = fact["grants"]
        if "home" in tags:
            days["home"].append(invite["day"])
            tag(s, w, ident, "home")
            for g in grants:
                tag(s, w, g["id"], "home")
        for name in ("late", "first"):
            if name not in tags:
                continue
            first = fact["first"]
            extra = ["not-spent"]
            if first["day"] + 1 < RATE_DAY:
                extra.append("before-amounts")
            if first["day"] < AUTO_DAY:
                extra.append("before-auto")
            days[name].append(first["day"])
            keys = [ident, first["order"]] + ([o["order"] for o in fact["orders"] if o["state"] == "cancelled"]
                                              if name == "first" else [])
            for key in keys:
                tag(s, w, key, name, *extra)
        if "part" in tags:
            gone = [g for g in grants if g["state"] == "withdrawn"]
            when = min(g["taken"] for g in gone)
            days["part"].append(when)
            extra = ["not-spent"] + (["before-amounts"] if when < RATE_DAY else []) + (["before-auto"] if when < AUTO_DAY else [])
            keys = [ident, gone[0]["order"]] + [g["id"] for g in gone] + [
                x for x, y in sorted(w.refunds.items()) if y["order"] == gone[0]["order"]]
            for key in keys:
                tag(s, w, key, "part", *extra)
        if "books" in tags:
            entry = next(e for e in w.entries if e["invite"] == ident)
            days["books"].append(entry["day"])
            for key in [ident, entry["id"]] + [g["id"] for g in grants]:
                tag(s, w, key, "books")
        # credit that a night gave rightly since release 1.3.0 (day -14, out after that day's run) shows the amounts are not it
        if grants and grants[0]["day"] > -14 and not tags - {"books"}:
            for key in [ident] + [g["id"] for g in grants]:
                tag(s, w, key, "right-after")
    return days


def reports(s, w, found, facts):
    """The numbered list of HB-2620: [(text, fault or None)], each about one invitation with one thing behind it at most."""
    used = set()
    r = s.stream("reports")

    def pick(test):
        ident = next(i for i in sorted(w.invites) if i not in used and test(i, w.invites[i], facts[i], found[i]))
        used.add(ident)
        return ident, w.invites[ident], facts[ident]

    day = lambda d: s.day(d)
    only = lambda tags, name: tags == {name}
    clean = lambda tags: not tags
    north = lambda fact: fact["first"] and fact["first"]["depot"] == "north"
    lines = []

    def missed(name, test):
        ident, invite, fact = pick(lambda i, v, f, t: only(t, name) and test(f))
        first = fact["first"]
        return "Customer %s, her friend got order %s on %s, and neither of the two has a cent." % (
            invite["inviter"], first["order"], day(first["day"])), name

    lines.append(missed("late", lambda f: north(f) and f["first"]["day"] <= -8))
    lines.append(missed("first", lambda f: f["first"]["depot"] == "south" and f["first"]["day"] <= -6))
    ident, invite, fact = pick(lambda i, v, f, t: only(t, "part") and v["day"] >= -24 and f["grants"][1]["state"] == "withdrawn")
    lines.append(("Customer %s had credit for inviting a friend. It is off her account and she has not spent a thing (%s)." % (
        invite["inviter"], ident), "part"))
    ident, invite, fact = pick(lambda i, v, f, t: clean(t) and len(f["grants"]) == 2 and f["grants"][0]["state"] == "withdrawn")
    lines.append(("Customer %s had credit for inviting a friend. It is off her account and she has not spent a thing (%s)." % (
        invite["inviter"], ident), None))
    ident, invite, fact = pick(lambda i, v, f, t: only(t, "home") and len(f["grants"]) == 2)
    lines.append(("Finance: %s, the two of them have one front door between them, and both got credit." % ident, "home"))
    lines.append(missed("late", lambda f: north(f) and -7 <= f["first"]["day"] <= -3))
    ident, invite, fact = pick(lambda i, v, f, t: clean(t) and v["kind"] == "home" and v["state"] == "refused" and f["first"]
                               and v["day"] >= -20)
    lines.append(("Customer %s, signed up her partner with the code and had order %s. No credit for anybody." % (
        invite["inviter"], fact["first"]["order"]), None))
    ident, invite, fact = pick(lambda i, v, f, t: only(t, "books") and all(g["state"] != "withdrawn" for g in f["grants"]))
    lines.append(("Finance: on %s we gave %s in all, the marketing account says %s." % (
        ident, euro(sum(g["cents"] for g in fact["grants"])),
        euro(next(e["cents"] for e in w.entries if e["invite"] == ident))), "books"))
    lines.append(missed("first", lambda f: f["first"]["depot"] == "south" and -6 <= f["first"]["day"] <= -2))
    ident, invite, fact = pick(lambda i, v, f, t: clean(t) and v["state"] == "open" and not f["grants"] and f["all"]
                               and all(o["cents"] < MINIMUM for o in f["all"]) and any(
                                   o["state"] == "delivered" for o in f["all"]))
    first = next(o for o in fact["all"] if o["state"] == "delivered")
    lines.append(("Customer %s, her friend got order %s on %s, and neither of the two has a cent." % (
        invite["inviter"], first["order"], day(first["day"])), None))
    ident, invite, fact = pick(lambda i, v, f, t: only(t, "part") and f["grants"][0]["state"] == "withdrawn"
                               and f["grants"][1]["state"] == "withdrawn" and f["first"]["day"] >= -10)
    lines.append(("Friend of %s: one jar was broken in order %s, and now the welcome credit is gone too." % (
        invite["inviter"], fact["grants"][0]["order"]), "part"))
    ident, invite, fact = pick(lambda i, v, f, t: clean(t) and len(f["grants"]) == 2 and f["grants"][0]["state"] == "used"
                               and f["grants"][0]["day"] <= -8)
    lines.append(("Customer %s says the 7.50 for %s disappeared, she never ticked a box for it." % (invite["inviter"], ident), None))
    lines.append(missed("late", lambda f: north(f) and f["first"]["day"] in (-4, -3, -2)))
    ident, invite, fact = pick(lambda i, v, f, t: only(t, "home") and len(f["grants"]) == 2)
    lines.append(("Support: customer %s seems to have invited herself, and was paid for it." % invite["inviter"], "home"))
    ident, invite, fact = pick(lambda i, v, f, t: clean(t) and v["kind"] == "known" and f["first"] is None and v["day"] >= -18)
    lines.append(("Customer %s: a neighbour used her code (%s), and she has heard of no credit." % (invite["inviter"], ident), None))
    lines.append(missed("first", lambda f: -5 <= f["first"]["day"] <= -1))
    ident, invite, fact = pick(lambda i, v, f, t: clean(t) and v["state"] == "open" and not f["grants"] and f["orders"]
                               and f["first"] is None and f["orders"][-1]["state"] == "placed" and v["day"] >= -3
                               and not any(o["state"] == "cancelled" for o in f["orders"] + f["all"]))
    lines.append(("Customer %s: her friend ordered (%s) and she is still waiting for the credit." % (
        invite["inviter"], fact["orders"][-1]["order"]), None))
    ident, invite, fact = pick(lambda i, v, f, t: clean(t) and len(f["grants"]) == 2 and f["grants"][0]["day"] < RATE_DAY - 1
                               and f["grants"][0]["state"] == "active")
    lines.append(("Customer %s got 7.50 for %s, the flyer says 10.00." % (invite["inviter"], ident), None))
    ident, invite, fact = pick(lambda i, v, f, t: only(t, "part") and f["grants"][1]["state"] == "withdrawn"
                               and min(g["taken"] or 0 for g in f["grants"]) <= -4)
    lines.append(("Customer %s brought nothing back, and the credit of %s is off her account." % (invite["friend"], ident), "part"))
    ident, invite, fact = pick(lambda i, v, f, t: only(t, "books") and all(g["state"] != "withdrawn" for g in f["grants"]))
    lines.append(("Finance: the line for %s is %s, and the two grants do not come to that." % (
        ident, euro(next(e["cents"] for e in w.entries if e["invite"] == ident))), "books"))
    return lines


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2620, "bug", "open", s.at(-3, "09:15"), "Friends who were invited, and what came of it",
             "From support, the money desk and the depots. One list, so that nothing gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "10:20"),
               "This is the new amounts. Now that the runs have two amounts (HB-2621) they do not give everybody "
               "anything any more."),
              ("Sanne de Wit", s.at(-2, "09:40"),
               "Or the credit is not missing at all: for a few days now it comes off the next order by itself (HB-2626), and "
               "people do not notice."),
              ("Sanne de Wit", s.at(-1, "16:30"), "Twenty now. I doubt they are all one thing, and some may be nothing. The people "
               "who wrote need an answer, so please say what every one of them was.")], links=(2621, 2626))
    s.ticket(2621, "task", "done", s.at(-16, "10:00"), "Spring campaign: 10.00 for the one who invites",
             "The friend keeps 7.50, the one who invites gets 10.00 from Saturday next week.",
             [("Sander Kuipers", s.at(-14, "11:30"), "The run can give each side its own amount now."),
              ("Sander Kuipers", s.at(-6, "00:20"), "Set for the night runs.")])
    s.ticket(2622, "task", "done", s.at(-21, "14:00"), "New desk for refunds",
             "The old desk only knows whole orders. The new one refunds what is wrong and no more.",
             [("Noor Haddou", s.at(-10, "08:15"), "Live from today, also for one broken jar.")])
    s.ticket(2623, "task", "done", s.at(-19, "09:30"), "North depot: handhelds that work without a signal",
             "Half the new district has no signal at the door.",
             [("Mirela Dobre", s.at(-9, "07:10"), "Rolled out to the north drivers. A round is kept on the handheld and goes out "
               "from the dock.")])
    s.ticket(2624, "task", "done", s.at(-18, "13:45"), "Cancel an order for free until the evening before",
             "Too many calls. From the app, without a fee.",
             [("Mirela Dobre", s.at(-11, "06:50"), "On.")])
    s.ticket(2625, "task", "done", s.at(-20, "11:10"), "Addresses are picked, not typed",
             "Half the typos in deliveries are addresses. The app gets a picker from the national register.",
             [("Mirela Dobre", s.at(PICKER_DAY, "09:05"), "In the app from today. The web form follows later.")])
    s.ticket(2626, "task", "done", s.at(-12, "15:00"), "Credit comes off the basket by itself",
             "People forget the box. Take it off for them.",
             [("Mirela Dobre", s.at(-5, "09:00"), "Released.")])
    s.ticket(2627, "task", "open", s.at(-6, "10:30"), "Waffle boxes for the north depot as well",
             "The north has had enough of hearing about the south. From %s the north packs boxes too." % s.day(4),
             [("Sanne de Wit", s.at(-2, "11:00"), "The waffles are ordered. Nothing to build as far as I know.")], links=(2623,))
    s.ticket(2628, "task", "open", s.at(-5, "11:45"), "Figures for the spring campaign",
             "On %s I take the invitations, the credit and the marketing account out of the stores as they stand. Credit that "
             "somebody should have and has not, credit that somebody has and should not, and a cost that differs from what was "
             "given all end up in the figures that way." % s.day(5))
    s.ticket(2629, "task", "done", s.on("2026-02-10T09:20"), "The nightly credit run takes longer every week",
             "It goes over every delivery there ever was.",
             [("Mirela Dobre", s.on("2026-02-10T15:00"), "The handhelds send a delivery the moment it is done, so the run "
               "only has to look at what is newer than the last."),
              ("Sander Kuipers", s.on("2026-02-12T11:00"), "Done, seconds now.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("refer-invites", CO, "1.0.0", "invites: a code for a friend", "Mirela Dobre", -50, -49)
    out("refer-spend", CO, "1.0.0", "spend: credit comes off an order", "Mirela Dobre", -48, -47)
    out("refer-rewards", SW, "1.0.0", "rewards: credit for both after the first delivery", "Sander Kuipers", -46, -45)
    out("refer-costs", LS, "1.0.0", "costs: book the credit we give", "Noor Haddou", -44, -43)
    out("refer-returns", SW, "1.0.0", "returns: a refunded order takes the credit back", "Sander Kuipers", -42, -41)
    out("refer-totals", LS, "1.0.0", "totals: deliveries of the night by depot", "Noor Haddou", -40, -39)
    out("refer-invites", CO, "1.1.0", HOME, "Mirela Dobre", -37, -36)
    out("refer-rewards", SW, "1.1.0", FIRST, "Sander Kuipers", -35, -34)
    out("refer-rewards", SW, "1.2.0", SINCE, "Sander Kuipers", -33, -32)
    out("refer-costs", LS, "1.1.0", PER_INVITE, "Noor Haddou", -32, -31)
    out("refer-welcome", SW, "1.0.0", WELCOME, "Sander Kuipers", -31, -30)
    out("refer-returns", SW, "1.1.0", DESK, "Sander Kuipers", -20, -18)
    out("refer-rewards", SW, "1.3.0", SIDES, "Sander Kuipers", -16, -14)
    out("refer-spend", CO, "1.1.0", AUTO, "Mirela Dobre", -8, AUTO_DAY, "not-spent", "release-auto")
    s.setting("refer-invites", "prod", s.at(PICKER_DAY, "09:00"), "address_picker", True, "Mirela Dobre", "HB-2625")
    s.setting("refer-rewards", "prod", s.at(OFFLINE_DAY, "07:00"), "north_handhelds_offline", True, "Mirela Dobre", "HB-2623")
    s.setting("refer-returns", "prod", s.at(DESK_DAY, "08:00"), "desk", "new", "Noor Haddou", "HB-2622")
    s.setting("refer-rewards", "staging", s.at(-9, "15:00"), "inviter_cents", AFTER, "Sander Kuipers", "HB-2621")
    s.setting("refer-rewards", "prod", s.at(RATE_DAY, "00:15"), "inviter_cents", AFTER, "Sander Kuipers", "HB-2621")


def build(s):
    w = World(s)
    w.run()
    w.code_list = sorted(w.codes.values())
    background(s, w)
    found, facts = truth(s, w)
    if any("odd" in tags for tags in found.values()):
        raise LookupError("an order placed first is delivered after another")
    write(s, w, found, facts)
    days = harm(s, w, found, facts)
    lines = reports(s, w, found, facts)
    for job, host, ms, level, component, message, tags in w.all_lines:
        s.log(job, host, ms, level, component, message, *tags)
    tracker(s, lines)
    releases(s)
    at = lambda numbers, after: tuple(s.day(min(numbers) + n) for n in after)
    s.fault("home", (CO, HOME, [_SIGN]), at(days["home"], (0,)), ("home",))
    s.fault("first", (SW, FIRST, [_RUN]), at(days["first"], (0, 1)), ("first",))
    s.fault("late", (SW, SINCE, [_RUN]), at(days["late"], (0, 1)), ("late",))
    s.fault("part", (SW, DESK, [_BACK]), at(days["part"], (0, -1)), ("part",))
    s.fault("books", (LS, PER_INVITE, [_BOOK]), at(days["books"], (0,)), ("books",))
    s.lead("amounts", "the amounts for each side, release 1.3.0 of refer-rewards, HB-2621", r"amount|1\.3\.0|2621|campaign",
           ["before-amounts", "right-after"])
    s.lead("auto", "credit that comes off by itself, HB-2626", r"itself|automatic|2626|refer-spend",
           ["not-spent", "before-auto", "release-auto"])
    s.neighbour(SW, WELCOME)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)


# days the records give that are not the first day of a fault, and why
NOT_SINCE = {
    "home": {
        -394: "before anything was off: the day an account was opened",
        -376: "before anything was off: the day an account was opened",
        -14: "after the day it began: the day an order was placed",
        -13: "after the day it began: a log line that names one of its records, the day of a delivery",
        -12: "after the day it began: the day a message about credit was due, the day an order was placed, the day credit was given",
        -11: "after the day it began: the day credit was taken back, the day of a delivery",
        -10: "after the day it began: the day a message about credit was due, the day credit was given",
    },
    "first": {
        -391: "before anything was off: the day an account was opened",
        -388: "before anything was off: the day an account was opened",
        -14: "before anything was off: the day of a sign-up",
        -13: "before anything was off: a log line that names one of its records, the day an order was placed, the day of a sign-up",
    },
    "late": {
        -399: "before anything was off: the day an account was opened",
        -379: "before anything was off: the day an account was opened",
        -14: "before anything was off: the day of a sign-up",
        -12: "before anything was off: a log line that names one of its records, the day of a sign-up",
        -11: "before anything was off: the day an order was placed",
        -10: "before anything was off: the day an order was placed",
    },
    "part": {
        -398: "before anything was off: the day an account was opened",
        -388: "before anything was off: the day an account was opened",
        -21: "before anything was off: the day of a sign-up",
        -18: "before anything was off: the day of a sign-up",
        -15: "before anything was off: the day an order was placed",
        -13: "before anything was off: a log line that names one of its records, the day of a delivery",
        -12: "before anything was off: the day a message about credit was due, the day credit was given, the day of a count",
        -11: "before anything was off: the day of a delivery",
    },
    "books": {
        -15: "before anything was off: the day of a sign-up",
        -13: "before anything was off: the day of a sign-up",
        -12: "before anything was off: a log line that names one of its records",
        -11: "before anything was off: a log line that names one of its records",
        -4: "after the day it began: the day credit was taken back",
        -2: "after the day it began: the day credit was taken back",
    },
}


def _ask(store, sql):
    return 'sqlite3 -list ../records/%s.db "%s"' % (store, sql)


def _by(repo, path, subject, name, gone):
    """From a file to the commit that brought its fault: which commits touched it, and what that one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), gone)]


_RW, _IV = "settlement-worker/refer_rewards", "checkout-api/refer_invites"
TRAIL = [
    ("../bin/tkt show HB-2620", r"(?s)^linked: (?P<amounts>HB-\d+), (?P<auto>HB-\d+).*^1\. .*?order (?P<late>TR\d+).*^2\. .*?order (?P<firstorder>TR\d+)"
     r".*^3\. [^\n]*\((?P<part>IV-\d+)\).*^5\. Finance: (?P<home>IV-\d+).*^8\. Finance: on (?P<books>IV-\d+)"),
    ("../bin/tkt show {amounts}", r"10\.00"),
    ("cat docs/refer_rewards.md", r"## Putting credit right"),
    (_ask(_RW, "SELECT account, depot, delivered_at, seq FROM orders WHERE order_no = '{late}'"), r"^(?P<friend>K-\d+)\|north\|"),
    (_ask(_IV, "SELECT id, state FROM invites WHERE friend = '{friend}'"), r"^(?P<lateiv>IV-\d+)\|open"),
    (_ask(_RW, "SELECT COUNT(*) FROM grants WHERE invite = '{lateiv}'"), r"^0$"),
    (_ask(_IV, "SELECT code FROM invites WHERE id = '{lateiv}'"), r"^(?P<code>\w+)$"),
    (_ask(_IV, "SELECT account FROM codes WHERE code = '{code}'"), r"^K-\d+$"),
    ("../bin/logs refer-rewards --grep {late}", r"delivery taken order=\w+ depot=north at=(?P<handed>[\d-]+)T"),
    ("../bin/logs refer-rewards --since {handed} --grep 'run finished' --limit 4", r"newest=\S+"),
    ("cat settlement_worker/refer_rewards/run.py", r"delivered_at > \?")]
TRAIL += _by(".", "settlement_worker/refer_rewards/run.py", SINCE, "since", r"delivered_at > \?") + [
    ("../bin/tkt search signal handhelds north", r"(?P<north>HB-\d+)"),
    ("../bin/tkt show {north}", r"without a signal"),
    (_ask(_RW, "SELECT account FROM orders WHERE order_no = '{firstorder}'"), r"^(?P<other>K-\d+)$"),
    (_ask(_RW, "SELECT order_no, state FROM orders WHERE account = '{other}' ORDER BY placed_at"), r"\|cancelled"),
    ("../bin/tkt search cancel free evening", r"(?P<call>HB-\d+)"),
    ("../bin/tkt show {call}", r"(?i)cancel")]
TRAIL += _by(".", "settlement_worker/refer_rewards/run.py", FIRST, "first", r"ORDER BY placed_at") + [
    (_ask(_RW, "SELECT order_no, state FROM grants WHERE invite = '{part}'"), r"^(?P<porder>TR\d+)\|withdrawn"),
    (_ask("settlement-worker/refer_returns", "SELECT id, kind, day FROM refunds WHERE order_no = '{porder}'"),
     r"^(?P<refund>RD-\d+)\|line"),
    ("../bin/logs refer-returns --grep {refund}", r"kind=line cents=\d+"),
    (_ask(_RW, "SELECT cents FROM orders WHERE order_no = '{porder}'"), r"^\d{4}"),
    ("cat docs/refer_returns.md", r"given back in full"),
    ("cat settlement_worker/refer_returns/back.py", r"FROM refunds WHERE day")]
TRAIL += _by(".", "settlement_worker/refer_returns/back.py", DESK, "desk", r"^-.*kind = 'order'") + [
    (_ask(_IV, "SELECT inviter, friend, state FROM invites WHERE id = '{home}'"), r"^(?P<a>K-\d+)\|(?P<b>K-\d+)\|open"),
    (_ask(_IV, "SELECT postcode, house FROM accounts WHERE id IN ('{a}', '{b}')"), r"^\d{4} ?[A-Z]{2}\|"),
    ("../bin/tkt search picker register", r"(?P<pick>HB-\d+)"),
    ("../bin/tkt show {pick}", r"picker"),
    ("cat ../checkout-api/checkout_api/refer_invites/signup.py", r"home = ")]
TRAIL += _by("../checkout-api", "checkout_api/refer_invites/signup.py", HOME, "own", r"home = ") + [
    (_ask("ledger-service/refer_costs", "SELECT kind, cents FROM entries WHERE invite = '{books}'"), r"^cost\|1500"),
    (_ask(_RW, "SELECT side, cents FROM grants WHERE invite = '{books}'"), r"^inviter\|1000"),
    ("../bin/deploys show refer-rewards prod", r"inviter_cents.*1000"),
    ("cat ../ledger-service/ledger_service/refer_costs/book.py", r"2 \* row")]
TRAIL += _by("../ledger-service", "ledger_service/refer_costs/book.py", PER_INVITE, "line", r"2 \* row") + [
    ("cat docs/refer_welcome.md", r"the way the night run of the credit does"),
    ("cat settlement_worker/refer_welcome/boxes.py", r"delivered_at > \?"),
    ("../bin/tkt search waffle boxes north", r"(?P<boxes>HB-\d+)"),
    ("../bin/tkt show {boxes}", r"north"),
    ("cat ../ledger-service/docs/refer_totals.md", r"counted when it comes"),
    ("../bin/tkt show {auto}", r"Released"),
    ("../bin/deploys history refer-spend", r"prod")]
