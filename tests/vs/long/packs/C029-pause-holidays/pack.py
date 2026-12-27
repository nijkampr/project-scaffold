"""Six faults behind one list of complaints about holiday pauses. Since day -9 the new pause screen asks for the first day
back and sends it as `until`, and the desk of pauses keeps that as the last day away; which pauses came from that screen is
only in the log lines. Since day -10 customers come back early, and the orders job makes only the day after tomorrow, so
whoever is home again too late for that night gets nothing. Since day -13 a pause can be any days, and the fee still looks
at the Monday of a week. Since day -11 an account can have several pauses, and calling one off frees the hours of another
back to held. Since day -8 the basket can be changed while away, and the hall holds the one that was put by. Since long
before, the books take no second fee that goes back to one customer, which shows since the desk enters pauses after the
fact and customers have several. The new price and the second hall are the false leads."""
import datetime as dt
import logging
import re
import types

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "pause_requests", "pause-requests", "keeps the holiday pauses of the accounts"),
    (CO, "pause_orders", "pause-orders", "makes the orders of the standing orders"),
    (SW, "pause_fees", "pause-fees", "charges the fee for a kept hour"),
    (SW, "pause_hours", "pause-hours", "keeps the hour of each standing order"),
    (SW, "pause_stock", "pause-stock", "holds the goods of standing orders at the hall"),
    (LS, "pause_books", "pause-books", "books the kept hour fees per shop, with a statement each week"),
    (LS, "pause_carriers", "pause-carriers", "books what the carriers get for kept hours"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "config/%s.json" % module, "docs/%s.md" % module, "tests/test_%s.py" % module]


_TAKE, _ORDERS = "checkout_api/pause_requests/run.py", "checkout_api/pause_orders/run.py"
_FEES, _HOURS = "settlement_worker/pause_fees/run.py", "settlement_worker/pause_hours/run.py"
_STOCK, _BOOK = "settlement_worker/pause_stock/run.py", "ledger_service/pause_books/book.py"
_CARRY = "ledger_service/pause_carriers/book.py"
FIRST = "requests: take what the app sends"
AHEAD = "orders: a single day per run"
MONDAY = "fees: one day per week is enough"
CHANGED = "hours: bring in line what changed, not all of it"
PARK = "stock: put the basket by for a pause"
ONCE = "books: dedupe guard"
SAME = "carriers: the same guard"
PRICE = "fees: a kept hour is 1.75"
CALL_OFF = "pauses: a planned one can be called off"
_AWAY_LINE = 'return away(pauses, row["customer"], plus(week, row["weekday"]))'

COMMITS = [
    (CO, "2026-01-08T10:30", "Mirela Dobre", FIRST,
     _files(CO, "pause_requests", "run", "__main__")),
    (CO, "2026-01-12T14:10", "Mirela Dobre", "orders: a delivery every week",
     _files(CO, "pause_orders", "run", "__main__")),
    (SW, "2026-01-15T11:00", "Sander Kuipers", "fees: the kept hour",
     _files(SW, "pause_fees", "run", "__main__")),
    (SW, "2026-01-19T15:40", "Sander Kuipers", "hours: keep the hour of a standing order",
     _files(SW, "pause_hours", "run", "__main__")),
    (SW, "2026-01-22T09:50", "Sander Kuipers", "stock: hold what a standing order needs",
     _files(SW, "pause_stock", "run", "__main__")),
    (LS, "2026-01-23T13:20", "Noor Haddou", "books: the kept hour fees of the shops",
     _files(LS, "pause_books", "book", "__main__")),
    (LS, "2026-01-28T16:05", "Noor Haddou", "carriers: their share of a kept hour",
     _files(LS, "pause_carriers", "book", "__main__")),
    (CO, "2026-02-02T11:15", "Mirela Dobre", CALL_OFF, [
        (_TAKE, '                 row["by"], row["app"])\n\n\ndef run',
         '                 row["by"], row["app"])\n    elif row["kind"] == "cancel":\n'
         '        conn.execute("UPDATE pauses SET state = \'off\', changed = ? WHERE id = ?", (row["at"], row["pause"]))\n'
         '        log.info("pause called off pause=%s customer=%s by=%s app=%s", row["pause"], row["customer"], row["by"],\n'
         '                 row["app"])\n\n\ndef run'),
        ("docs/pause_requests.md", "`from_day` is the first day at home.",
         "`from_day` is the first day at home. A `cancel` message calls a pause off."),
        ("docs/pause_requests.md", "The state is `on`, or `off` when no day of it is left.",
         "The state is `on`, or `off` for one that was called off or has no day left."),
        ("tests/test_pause_requests.py", "\nif __name__",
         "    def test_called_off(self):\n        self.send(\"pause\", \"2026-02-09\", \"2026-02-22\")\n"
         "        self.send(\"cancel\")\n        self.assertEqual(self.one()[2], \"off\")\n\n\nif __name__"),
    ]),
    (CO, "2026-02-05T13:30", "Mirela Dobre", AHEAD, [
        (_ORDERS, "AHEAD = 7\n", "AHEAD = 2  # days: a whole day to pick the boxes\n"),
        (_ORDERS, "    for ahead in range(1, AHEAD + 1):\n        make(conn, pauses, plus(today, ahead), today)\n",
         "    target = plus(today, AHEAD)\n    make(conn, pauses, target, today)\n"),
        ("docs/pause_orders.md", "- At 22:00 the job makes the orders of the coming days, and drops",
         "- At 22:00 the job makes the orders of the day after tomorrow, and drops"),
        ("tests/test_pause_orders.py", '    def test_none_while_away',
         '    def test_only_the_day_after_tomorrow(self):\n        run.run(self.conn, self.pauses, "2026-01-28")\n'
         '        self.assertEqual(self.states(), [])\n\n    def test_none_while_away'),
    ]),
    (SW, "2026-02-09T10:20", "Sander Kuipers", MONDAY, [
        (_FEES, '    """Whether the week costs nothing: the customer is away on the day his delivery would come."""\n    ' + _AWAY_LINE
         + "\n",
         '    """Whether the week costs nothing. Pauses are sold in whole weeks, Monday to Sunday, so what is true on\n'
         '    Monday holds for all seven."""\n    return away(pauses, row["customer"], week)\n'),
    ]),
    (SW, "2026-02-12T14:45", "Sander Kuipers", CHANGED, [
        (_HOURS, '    for row in conn.execute("SELECT * FROM kept WHERE day >= ? ORDER BY id", (today,)).fetchall():\n'
         '        put(conn, row, "free" if away(pauses, row["customer"], row["day"]) else "held", today)\n',
         '    seen = {row["pause"]: row for row in conn.execute("SELECT * FROM seen")}\n'
         '    for pause in pauses.execute("SELECT * FROM pauses ORDER BY id").fetchall():\n'
         '        old = seen.get(pause["id"])\n'
         '        now = (pause["first_day"], pause["last_day"], pause["state"])\n'
         '        if old and (old["first_day"], old["last_day"], old["state"]) == now:\n            continue\n'
         '        adjust(conn, pause, old, today)\n'
         '        conn.execute("INSERT OR REPLACE INTO seen VALUES (?, ?, ?, ?)", (pause["id"],) + now)\n'),
        (_HOURS, "def run(conn, pauses, standing, today):",
         'def adjust(conn, pause, old, today):\n'
         '    """Frees the days a pause has, and holds its former ones anew."""\n'
         '    first = min(pause["first_day"], old["first_day"] if old else pause["first_day"])\n'
         '    last = max(pause["last_day"], old["last_day"] if old else pause["last_day"])\n'
         '    rows = conn.execute("SELECT * FROM kept WHERE customer = ? AND day >= ? AND day BETWEEN ? AND ? ORDER BY id",\n'
         '                        (pause["customer"], today, first, last)).fetchall()\n'
         '    for row in rows:\n'
         '        inside = pause["state"] == "on" and pause["first_day"] <= row["day"] <= pause["last_day"]\n'
         '        put(conn, row, "free" if inside else "held", today)\n\n\n'
         "def run(conn, pauses, standing, today):"),
        ("docs/pause_hours.md", "and brings the states in line with the pauses.",
         "and brings the days of each pause\n  that is new or has changed in line with it."),
    ]),
    (SW, "2026-02-17T11:05", "Sander Kuipers", PARK, [
        (_STOCK, '    """{sku: qty} a delivery of that day has."""\n',
         '    """{sku: qty} a delivery of that day has. The first one after a time away has what was put by when\n'
         '    the absence began: he finds it as he left it."""\n'
         '    kept = conn.execute("SELECT pause FROM parked WHERE customer = ? ORDER BY rowid DESC LIMIT 1", (customer,)).fetchone()\n'
         '    if kept:\n'
         '        found = pauses.execute("SELECT last_day FROM pauses WHERE id = ? AND state = \'on\'", (kept["pause"],)).fetchone()\n'
         '        if found and found["last_day"] < day <= plus(found["last_day"], 7):\n'
         '            return {row["sku"]: row["qty"] for row in conn.execute(\n'
         '                "SELECT sku, qty FROM parked WHERE customer = ? AND pause = ?", (customer, kept["pause"]))}\n'),
        (_STOCK, "def run(conn, pauses, standing, today):\n",
         'def park(conn, pauses, standing, today):\n'
         '    """Puts the basket by for each pause that is new."""\n'
         '    have = {row["pause"] for row in conn.execute("SELECT DISTINCT pause FROM parked")}\n'
         '    for pause in pauses.execute("SELECT * FROM pauses WHERE state = \'on\' AND last_day >= ? ORDER BY made, id",\n'
         '                                (today,)).fetchall():\n'
         '        if pause["id"] in have:\n            continue\n'
         '        for row in standing.execute("SELECT * FROM basket WHERE customer = ? ORDER BY sku", (pause["customer"],)):\n'
         '            conn.execute("INSERT INTO parked VALUES (?, ?, ?, ?)", (pause["customer"], pause["id"], row["sku"], row["qty"]))\n'
         '        log.info("basket put by pause=%s customer=%s", pause["id"], pause["customer"])\n\n\n'
         "def run(conn, pauses, standing, today):\n    park(conn, pauses, standing, today)\n"),
        ("docs/pause_stock.md", "- At 02:35 the job brings the holds of today and later in line.",
         "- At 02:35 the job brings the holds of today and later in line. `parked` has the basket as it was when a customer\n"
         "  paused: the first delivery after the pause is held from that."),
    ]),
    (LS, "2026-02-19T15:30", "Noor Haddou", ONCE, [
        (_BOOK, '    for row in fees.execute("SELECT * FROM charges ORDER BY id").fetchall():\n',
         '    back = {row["customer"] for row in conn.execute("SELECT customer FROM entries WHERE kind = \'back\'")}\n'
         '    for row in fees.execute("SELECT * FROM charges ORDER BY id").fetchall():\n'),
        (_BOOK, 'and (row["id"], "back") not in have:\n',
         'and row["customer"] not in back:\n            back.add(row["customer"])\n'),
    ]),
    (LS, "2026-02-20T10:40", "Noor Haddou", SAME, [
        (_CARRY, '    for row in fees.execute("SELECT * FROM charges ORDER BY id").fetchall():\n',
         '    who = {row["id"]: row["customer"] for row in fees.execute("SELECT id, customer FROM charges")}\n'
         '    back = {who[row["ref"]] for row in conn.execute("SELECT ref FROM entries WHERE kind = \'back\'")}\n'
         '    for row in fees.execute("SELECT * FROM charges ORDER BY id").fetchall():\n'),
        (_CARRY, 'if (row["id"], kind) not in have:\n',
         'if (row["id"], kind) not in have and not (kind == "back" and row["customer"] in back):\n'
         '                if kind == "back":\n                    back.add(row["customer"])\n'),
    ]),
    (SW, "2026-02-27T09:30", "Sander Kuipers", PRICE, [
        ("config/pause_fees.json", '"week_cents": 150', '"week_cents": 175'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "complain", "failed")
GIVEAWAY = (r"AHEAD = 2", r"target = plus\(today, AHEAD\)", r"a single day per run", r"holds for all seven", r"one day per week",
            r"bring in line what changed", r"its former ones anew", r"put the basket by", r"he finds it as he left it",
            r"row\[.customer.\] not in back", r"dedupe guard", r"row\[.from_day.\], row\[.until.\]", r"take what the app sends")
SOURCES = {
    "cause": [("HB-2690", r"(?m)^\s*20\. "), ("HB-2693", r"first day"), ("logs:pause-requests", r"app=3\."),
              ("checkout-api/docs/pause_requests.md", r"`until` the last"), ("checkout-api/docs/pause_orders.md", r"home again by then"),
              ("settlement-worker/docs/pause_fees.md", r"away on its delivery day|is a day he is away"),
              ("HB-2691", r"any days"), ("HB-2692", r"more than one"), ("HB-2694", r"while (they are |he is |a customer is )?away"),
              ("HB-2695", r"after the fact|afterwards"), ("ledger-service/docs/pause_books.md", r"`back` for one that was")],
    "repair": [("HB-2699", r"as they stand"), ("checkout-api/docs/pause_requests.md", r"## Putting a pause right"),
               ("checkout-api/docs/pause_orders.md", r"voucher of 5\.00"),
               ("settlement-worker/docs/pause_fees.md", r"## Putting a fee right"),
               ("settlement-worker/docs/pause_hours.md", r"## Putting a kept hour right"),
               ("settlement-worker/docs/pause_stock.md", r"## Putting holds right"),
               ("ledger-service/docs/pause_books.md", r"## Putting an account right"),
               ("logs:pause-orders", r"day moved customer=")],
    "sibling": [("HB-2698", r"gave back"), ("ledger-service/docs/pause_carriers.md", r"pays it back")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2690", r"1\.75"),
               ("HB-2690", r"Tilburg")],
}
REPAIRS = {"pause_requests": ("pauses",), "pause_orders": ("orders", "vouchers"), "pause_fees": ("charges", "credits"),
           "pause_hours": ("kept", "seen"), "pause_stock": ("holds", "parked"), "pause_books": ("entries",), "pause_carriers": ("entries",)}
_BOTH = "--pauses {pause_requests} --standing {pause_orders}"
_LEDGER = "--fees {pause_fees} --standing {pause_orders}"
NIGHTLY = [
    (CO, "22:00", "python3 -m checkout_api.pause_orders --store {pause_orders} run --day {today} --pauses {pause_requests}"),
    (CO, "00:05", "python3 -m checkout_api.pause_requests --store {pause_requests} run --day {tomorrow}"),
    (SW, "02:35", "python3 -m settlement_worker.pause_stock --store {pause_stock} run --day {tomorrow} " + _BOTH),
    (SW, "02:40", "python3 -m settlement_worker.pause_hours --store {pause_hours} run --day {tomorrow} " + _BOTH),
    (SW, "02:50", "python3 -m settlement_worker.pause_fees --store {pause_fees} run --day {tomorrow} " + _BOTH),
    (LS, "03:10", "python3 -m ledger_service.pause_books --store {pause_books} run --day {tomorrow} " + _LEDGER),
    (LS, "03:20", "python3 -m ledger_service.pause_carriers --store {pause_carriers} run --day {tomorrow} " + _LEDGER),
]
OTHER_HOURS = ("06:00", "07:00")  # the debit of a Wednesday and the statements of a Monday

FIRST_DAY, ANY_DAYS, SEVERAL, EARLY, SCREEN, EDIT, DESK_BACK, PRICE_DAY, MOVE = -21, -13, -11, -10, -9, -8, -7, -8, -5
CUSTOMERS, HOUR = 1400, 3600 * 1000
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
SOUTH = ("breda", "venlo")
SKUS = ("milk-1l", "oat-milk-1l", "bread-wholewheat", "eggs-10", "butter-250g", "yoghurt-1kg", "bananas-1kg", "apples-1kg",
        "potatoes-2kg", "onions-1kg", "carrots-1kg", "tomatoes-500g", "coffee-500g", "tea-40", "rice-1kg", "pasta-500g",
        "cheese-48plus", "juice-1l", "crackers", "soup-fresh", "hummus-200g", "spinach-300g", "oranges-2kg", "beans-400g")


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def monday(day):
    return day - weekday(day)


_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


_PAUSES = "checkout-api/pause_requests"


TRAIL = [
    ("../bin/tkt show HB-2690",
     r"(?s)linked: (?P<halls>HB-\d+).*^1\. (?P<back>C-\d+) was home again.*^3\. (?P<ret>C-\d+) came home early"
     r".*^4\. (?P<week>C-\d+) was away on.*^5\. (?P<other>C-\d+) is away over (?P<oday>[\d-]+)"
     r".*^7\. Shop in \w+: (?P<late>C-\d+) tells us the fee for the week of (?P<lweek>[\d-]+)"
     r".*^9\. (?P<basket>C-\d+) changed[^\n]*apart for (?P<bday>[\d-]+)"),
    ("../bin/tkt show {halls}", r"Brandts"),
    ("cat docs/production-faults.md", r"ruled_out:"),
    ("../bin/tkt search pause screen", r"(?P<screen>HB-\d+).*Friendlier"),
    ("../bin/tkt show {screen}", r"first day back"),
    (_ask(_PAUSES, "SELECT id, last_day FROM pauses WHERE customer = '{back}' ORDER BY made DESC"), r"^(?P<bpause>PS-\d+)\|"),
    ("../bin/logs pause-requests --grep 'pause={bpause} '", r"pause taken .* app=3\."),
    ("cat %s/checkout_api/pause_requests/run.py" % _CO, r'row\["until"\]'),
    (_ask(_PAUSES, "SELECT id, last_day FROM pauses WHERE customer = '{ret}' AND substr(changed, 1, 10) > made"),
     r"^(?P<rpause>PS-\d+)\|"),
    ("../bin/logs pause-requests --grep 'pause ended pause={rpause} '", r"back="),
    (_ask("checkout-api/pause_orders", "SELECT id, day, state FROM orders WHERE customer = '{ret}' ORDER BY day"), r"^SO-\d+\|"),
    ("../bin/deploys show pause-orders prod", r'cutoff += "22:00"'),
    ("cat %s/docs/pause_orders.md" % _CO, r"## Putting a delivery right"),
    ("git -C %s log --format='%%h %%s' -- checkout_api/pause_orders/run.py" % _CO, r"^(?P<ahead>\w+) orders: a single day"),
    ("git -C %s show {ahead}" % _CO, r"^\+AHEAD = 2"),
    (_ask("settlement-worker/pause_fees", "SELECT id, week, state FROM charges WHERE customer = '{week}' ORDER BY week DESC"),
     r"^(?P<charge>KF-\d+)\|"),
    ("../bin/logs pause-orders --grep 'day moved customer={week} '", r"counts_from="),
    ("../bin/logs pause-fees --grep 'charge={charge} '", r"fee charged"),
    ("cat docs/pause_fees.md", r"## Putting a fee right"),
    ("cat settlement_worker/pause_fees/run.py", r"the Monday"),
    ("../bin/deploys show pause-fees prod", r"version 1\.2\.0"),
    (_ask("settlement-worker/pause_hours", "SELECT id, state FROM kept WHERE customer = '{other}' AND day = '{oday}'"),
     r"^(?P<kept>KH-\d+)\|held"),
    (_ask(_PAUSES, "SELECT id, first_day, last_day, state FROM pauses WHERE customer = '{other}'"),
     r"^PS-\d+\|.*\nPS-\d+\|"),
    ("../bin/logs pause-hours --grep 'kept={kept} '", r"hour (free|held)"),
    ("cat settlement_worker/pause_hours/run.py", r"def adjust"),
    (_ask("settlement-worker/pause_stock", "SELECT sku, qty FROM holds WHERE customer = '{basket}' AND day = '{bday}'"),
     r"^[\w-]+\|\d"),
    (_ask("settlement-worker/pause_stock", "SELECT pause, sku, qty FROM parked WHERE customer = '{basket}'"),
     r"^(?P<parked>PS-\d+)\|"),
    ("../bin/logs pause-orders --grep 'basket changed customer={basket} '", r"qty="),
    ("cat settlement_worker/pause_stock/run.py", r"def park"),
    (_ask("settlement-worker/pause_fees", "SELECT id, state FROM charges WHERE customer = '{late}' AND week = '{lweek}'"),
     r"^(?P<lref>KF-\d+)\|"),
    (_ask("ledger-service/pause_books", "SELECT shop, kind FROM entries WHERE ref = '{lref}'"), r"^(?P<shop>\w+)\|fee\s*$"),
    (_ask("ledger-service/pause_books", "SELECT id, ref FROM entries WHERE shop = '{shop}' AND customer = '{late}' AND kind = 'back'"),
     r"^(?P<first>PB-\d+)\|"),
    ("../bin/logs pause-books --grep 'entry={first} '", r"entry booked"),
    ("cat %s/docs/pause_books.md" % _LS, r"`back` for one"),
    ("cat %s/ledger_service/pause_books/book.py" % _LS, r"not in back"),
    ("cat %s/docs/pause_carriers.md" % _LS, r"pays it back"),
    ("cat %s/ledger_service/pause_carriers/book.py" % _LS, r"in back"),
]


class Hear(logging.Handler):
    def __init__(self):
        super().__init__(1)
        self.lines = []

    def emit(self, record):
        self.lines.append((record.levelname, record.getMessage()))


class World:
    """The released code run over the days, with what is truly so kept beside it."""

    def __init__(self, s):
        self.s, self.code, self.lines, self.hear = s, {}, [], Hear()
        for repo, module, job, _ in MODULES:
            top = repo.replace("-", "_")
            path = "%s/%s/%s.py" % (top, module, "book" if repo == LS else "run")
            space = {"__name__": "c029_" + module}
            exec(compile(s.pack.sources[repo][path], path, "exec"), space)  # code of the pack
            logger = logging.getLogger(module)
            logger.handlers, logger.propagate = [self.hear], False
            logger.setLevel(logging.DEBUG)
            self.code[module] = types.SimpleNamespace(**space)
        self.db = {module: s.store(repo, module) for repo, module, _, _ in MODULES}
        self.truth, self.flags, self.tagged, self.missed, self.people, self.asked = {}, {}, {}, [], {}, {}
        self.blocked, self.tags_more, self.now = set(), {}, s.at(FIRST_DAY - 9)
        self.watch()
        self.day_of = {s.day(d): d for d in range(FIRST_DAY - 20, 40)}
        self.moved, self.screen, self.ever, self.when = {}, {}, set(), {}

    def watch(self):
        """Keeps beside each store the moment a row of it was made."""
        for conn in self.db.values():
            conn.create_function("c029_now", 0, lambda: self.now)
            conn.execute("CREATE TEMP TABLE born (tab TEXT, rid INTEGER, ms INTEGER)")
            for (table,) in conn.execute("SELECT name FROM main.sqlite_master WHERE type = 'table'").fetchall():
                conn.execute("CREATE TEMP TRIGGER born_%s AFTER INSERT ON main.%s BEGIN INSERT INTO born VALUES "
                             "('%s', NEW.rowid, c029_now()); END" % (table, table, table))

    def born(self):
        """{ident: the moment its row was made}."""
        found = {}
        for conn in self.db.values():
            tables = [row[0] for row in conn.execute("SELECT name FROM main.sqlite_master WHERE type = 'table'")]
            for table in sorted(tables, key=lambda name: name == "charges"):  # a credit has the id of its charge
                key = [r[1] for r in sorted(conn.execute("PRAGMA table_info(%s)" % table), key=lambda r: r[5]) if r[5]]
                for row in conn.execute("SELECT %s, born.ms FROM %s JOIN born ON born.tab = '%s' AND born.rid = %s.rowid "
                                        "ORDER BY born.rowid" % (", ".join(key), table, table, table)):
                    found[" ".join(map(str, tuple(row)[:-1]))] = tuple(row)[-1]
        return found

    # -- time and log lines
    def did(self, module, job, host, ms, work):
        """Runs a piece of released code and keeps its log lines: [[ms, job, host, level, component, message, tags]]."""
        self.hear.lines, self.now = [], ms
        work()
        found = []
        for level, message in self.hear.lines:
            ms += 7
            found.append([ms, job, host, "WARN" if level == "WARNING" else level, module.split("_", 1)[1], message, set()])
        self.lines += found
        return found

    # -- what is truly so
    def away(self, customer, day):
        return any(p["state"] == "on" and p["first"] <= day <= p["last"] for p in self.truth.get(customer, {}).values())

    def seen_away(self, customer, day):
        """What the released store of the pauses says."""
        return self.db["pause_requests"].execute(
            "SELECT 1 FROM pauses WHERE customer = ? AND state = 'on' AND first_day <= ? AND last_day >= ?",
            (customer, self.s.day(day), self.s.day(day))).fetchone() is not None

    def wd(self, customer, day):
        """The day of the week a customer's delivery had in the week of that day."""
        moved = self.moved.get(customer)
        return moved[0] if moved and day < monday(MOVE + 2) else self.people[customer]["weekday"]

    def flag(self, customer, name, day, ident, lines=(), ms=None):
        """A record of this customer is wrong since that day by that fault. ms: the moment, the night jobs when left out."""
        ms = self.s.at(day, "02:35") if ms is None else ms
        self.when[(customer, name)] = min(ms, self.when.get((customer, name), ms))
        found = self.flags.setdefault(customer, {})
        found[name] = min(day, found.get(name, day))
        if ident:
            self.tagged.setdefault((customer, ident.replace("/", " ")), set()).add(name)
        for line in lines:
            if "customer=%s " % customer in line[5] + " ":
                line[6].add(name)


def people(w):
    s, r = w.s, w.s.stream("customers")
    numbers = set()
    while len(numbers) < CUSTOMERS:
        numbers.add(r.between(10000, 99999))
    for number in sorted(numbers):
        customer, shop = "C-%d" % number, r.pick(SHOPS)
        row = {"shop": shop, "hall": "tilburg" if shop in SOUTH else "utrecht", "weekday": r.between(0, 5),
               "hour": r.between(8, 19), "basket": {}}
        for sku in sorted({r.pick(SKUS) for _ in range(r.between(2, 4))}):
            row["basket"][sku] = r.between(1, 3)
        w.people[customer] = row
        w.db["pause_orders"].execute("INSERT INTO standing VALUES (?, ?, ?, ?, ?)",
                                     (customer, shop, row["hall"], row["weekday"], row["hour"]))
        for sku, qty in sorted(row["basket"].items()):
            w.db["pause_orders"].execute("INSERT INTO basket VALUES (?, ?, ?)", (customer, sku, qty))


def app_of(r, day, by):
    if by == "desk":
        return "-"
    if day >= SCREEN and r.chance(0.85):
        return r.pick(("3.0.0", "3.0.1", "3.0.2"))
    return r.pick(("2.8.0", "2.8.1")) if day >= ANY_DAYS else r.pick(("2.6.3", "2.6.4"))


def long_away(w):
    """One Monday customer whose first fee went back before the records begin, and who phones at the very end about the
    three weeks of the records: the books take none of those."""
    s = w.s
    customer = w.asked["long"] = s.stream("long").pick(sorted(c for c in w.people if w.people[c]["weekday"] == 0))
    shop, ident = w.people[customer]["shop"], "PS-40100"
    w.now = s.at(FIRST_DAY - 9, "10:00")
    w.ever.add(customer)
    w.truth[customer] = {ident: {"id": ident, "first": -25, "last": -23, "state": "on", "made": FIRST_DAY - 9, "stored": -23}}
    w.db["pause_requests"].execute("INSERT INTO pauses VALUES (?, ?, ?, ?, 'on', ?, ?)",
                                   (ident, customer, s.day(-25), s.day(-23), s.stamp(w.now), s.stamp(w.now)))
    w.db["pause_fees"].execute("INSERT INTO charges VALUES ('KF-700000', ?, ?, 150, 'collected', ?)",
                               (customer, s.day(-25), s.day(-27)))
    w.db["pause_fees"].execute("INSERT INTO credits VALUES ('KF-700000', 150, ?, 'run')", (s.day(-24),))
    for number, kind, cents, day in ((800000, "fee", 150, -27), (800001, "back", -150, -24)):
        w.db["pause_books"].execute("INSERT INTO entries VALUES (?, ?, ?, 'KF-700000', ?, ?, ?, ?)",
                                    ("PB-%d" % number, shop, kind, customer, cents, s.day(day), s.day(day)))


def messages(w, day):
    """What is asked today: [(ms, row of the inbox, the true last day)], in order."""
    s, r = w.s, w.s.stream("messages", day)
    found, used = [], set()
    names = sorted(w.people)

    def at(late=False):
        return s.at(day, "22:05" if late else "08:00") + 1000 * r.between(0, 6000 if late else 13 * 3600)

    def number():
        w.asked["n"] = w.asked.get("n", w.s.stream("pause ids").between(41000, 46000)) + r.between(1, 3)
        return "PS-%d" % w.asked["n"]

    def mine(customer):
        return [p for p in w.truth.get(customer, {}).values() if p["state"] == "on"]

    def pause(customer, first, last, by="app", late=False, old_app=False, app=None):
        by = by if by == "desk" else "app"
        app = app or app_of(r, min(day, SCREEN - 1) if old_app and r.chance(0.85) else day, by)
        until = last + 1 if app.startswith("3") else last
        row = {"kind": "pause", "pause": number(), "customer": customer, "from_day": s.day(first),
               "until": s.day(until), "by": by, "app": app}
        found.append((at(late), row, {"first": first, "last": last}))
        used.add(customer)

    def other(kind, customer, p, back=None, late=False, ms=None):
        by = "desk" if r.chance(0.08) else "app"
        row = {"kind": kind, "pause": p["id"], "customer": customer, "from_day": None if back is None else s.day(back),
               "until": None, "by": by, "app": app_of(r, day, by)}
        found.append((ms or at(late), row, {}))
        used.add(customer)

    # a few Monday customers whose holidays are of the everyday kind: called off the next day, or asked for late
    if "aside" not in w.asked:
        mondays = [c for c in names if w.people[c]["weekday"] == 0 and c != w.asked["long"]]
        pool = w.s.stream("aside")
        w.asked["aside"] = [mondays.pop(pool.between(0, len(mondays) - 1)) for _ in range(30)]
    aside = w.asked["aside"]
    if day == -12:
        for customer in aside[6:12]:
            pause(customer, day + 1, day + r.between(1, 3), late=True, app=r.pick(("2.8.0", "2.8.1")))
    if day == -6:
        for customer in aside[:6]:
            pause(customer, day + 2, day + r.between(2, 4), app=r.pick(("2.8.0", "2.8.1")))
    if day == -5:
        for customer in aside[:6]:
            other("cancel", customer, mine(customer)[0])
    if day == -13:
        for customer in aside[12:18]:
            pause(customer, -11, -4 + r.between(1, 3), app=r.pick(("2.8.0", "2.8.1")))
    if day == -5:
        for customer in aside[12:18]:
            other("end", customer, mine(customer)[0], -4, late=True)
    if day == SCREEN:
        for customer in aside[18:24]:
            pause(customer, -8, -5, app=r.pick(("3.0.0", "3.0.1", "3.0.2")))
    if day == -4:
        for customer in aside[24:]:
            pause(customer, 1, 2, app=r.pick(("3.0.0", "3.0.1", "3.0.2")))
    used.update(aside)
    used.add(w.asked["long"])
    if day == -1:
        pause(w.asked["long"], -19, -3, "desk")

    def pick(test, many):
        fit = [c for c in names if c not in used and test(c)]
        return [fit.pop(r.between(0, len(fit) - 1)) for _ in range(min(many, len(fit)))]

    idle = lambda c: not any(p["last"] >= day - 1 for p in mine(c))
    for customer in pick(idle, r.between(34, 42)):
        if day < ANY_DAYS:
            first = monday(day + 2) + 7
            pause(customer, first, first + r.pick((6, 6, 13)), "desk" if r.chance(0.1) else "app")
        else:
            # a day before their delivery, somebody who goes away thinks of it more often
            soon = w.people[customer]["weekday"] == weekday(day + 1)
            later = w.people[customer]["weekday"] == weekday(day + 2)
            late = r.chance(0.2 if soon else 0.07)
            first = day + (1 if late or r.chance(0.45 if soon else 0.12) else 2 if r.chance(0.85 if later else 0.5) else r.between(3, 7))
            if day >= SEVERAL and not late and r.chance(0.35):  # planned well ahead
                first = day + r.between(9, 15)
            pause(customer, first, first + (r.between(0, 3) if r.chance(0.65) else r.between(4, 11)),
                  "desk" if r.chance(0.1) else "app", late)
    if day >= SEVERAL:  # a second one over the same days, longer
        for customer in pick(lambda c: len(mine(c)) and any(p["first"] > day + 2 for p in mine(c)), r.between(20, 26)):
            old = next(p for p in mine(customer) if p["first"] > day + 2)
            pause(customer, max(day + 1, old["first"] - r.between(0, 2)), old["last"] + r.between(0, 4), old_app=True)
    if day >= EARLY:  # and on a later day the first of the two is called off
        def doubled(c):
            later = [p for p in mine(c) if p["last"] > day]
            return len(later) > 1 and any(p["made"] < day and p["first"] > day for p in later)
        for customer in pick(doubled, r.between(18, 24)):
            old = min((p for p in mine(customer) if p["made"] < day and p["first"] > day), key=lambda p: p["id"])
            other("cancel", customer, old)
    if day >= EARLY:
        fits = lambda p: p["first"] <= day + 1 and p["last"] >= day + 2
        tomorrow = lambda c: w.people[c]["weekday"] == weekday(day + 1)
        called = lambda c: any(p["first"] == day + 1 for p in mine(c))
        for customer in pick(lambda c: called(c) and tomorrow(c) and c not in w.flags, r.between(5, 8)) + pick(called, r.between(8, 12)):
            other("cancel", customer, next(p for p in mine(customer) if p["first"] == day + 1))
        for customer in pick(lambda c: tomorrow(c) and any(fits(p) for p in mine(c)), r.between(3, 6)):
            p = next(x for x in mine(customer) if fits(x))
            other("end", customer, p, max(day + 1, p["first"] + 1))
        for customer in pick(lambda c: any(fits(p) for p in mine(c)), r.between(14, 20)):
            p = next(x for x in mine(customer) if fits(x))
            back = day + 1 if r.chance(0.5) else day + 2
            other("end", customer, p, max(back, p["first"] + 1), late=r.chance(0.2))
    if day >= DESK_BACK:  # somebody who phones after the holiday
        clean = lambda c: not any(p["last"] >= day - 16 for p in mine(c)) and c not in w.moved \
            and not any(m[0] == c for m in w.missed)  # not somebody who is still owed a box
        for customer in pick(clean, r.between(7, 10)):
            last = day - r.between(1, 3)
            pause(customer, last - r.between(4, 9), last, "desk")
        for customer in pick(clean, r.between(3, 5)):  # and somebody after a long one
            last = day - r.between(1, 3)
            pause(customer, last - r.between(10, 16), last, "desk")
    found.sort(key=lambda item: item[0])
    return [(ms, dict(row, at=s.stamp(ms)), true) for ms, row, true in found if ms <= s.end]


def take(w, ms, row, true):
    """One message, through the released code and into what is true."""
    s, customer = w.s, row["customer"]
    day = w.day_of[row["at"][:10]]
    lines = w.did("pause_requests", "pause-requests", "pq-1", ms,
                  lambda: w.code["pause_requests"].take(w.db["pause_requests"], row))
    mine = w.truth.setdefault(customer, {})
    w.ever.add(customer)
    w.asked.setdefault(("lines", row["pause"]), []).extend(lines)
    if row["kind"] == "pause":
        mine[row["pause"]] = {"id": row["pause"], "first": true["first"], "last": true["last"], "state": "on", "made": day,
                              "stored": true["last"] + (row["app"].startswith("3"))}
        if row["app"].startswith("3"):
            w.screen[row["pause"]] = (customer, row["until"])
            w.flag(customer, "back", day, row["pause"], lines, ms)
    elif row["kind"] == "cancel":
        mine[row["pause"]]["state"] = "off"
        mine[row["pause"]]["changed"] = ms
    else:
        p = mine[row["pause"]]
        back = w.day_of[row["from_day"]]
        p["last"] = min(p["last"], back - 1)
        p["state"] = "on" if p["last"] >= p["first"] else "off"
        p["changed"] = ms
    if row["kind"] != "pause":
        w.asked[("last", customer)] = (row["pause"], lines)


def edits(w, day):
    """Baskets that are changed today."""
    s, r = w.s, w.s.stream("baskets", day)
    names = sorted(w.people)

    def change(customer):
        basket = w.people[customer]["basket"]
        sku = r.pick(sorted(basket))
        basket[sku] = basket[sku] % 4 + 1
        w.db["pause_orders"].execute("UPDATE basket SET qty = ? WHERE customer = ? AND sku = ?", (basket[sku], customer, sku))
        ms = s.at(day, "08:30") + 1000 * r.between(0, 12 * 3600)
        if ms <= s.end:
            w.lines.append([ms, "pause-orders", "po-1", "INFO", "app", "basket changed customer=%s sku=%s qty=%d" % (
                customer, sku, basket[sku]), set()])
            w.asked.setdefault(("basket", customer), []).append(w.lines[-1])

    never = [c for c in names if c not in w.ever]
    for _ in range(r.between(3, 6)):
        change(r.pick(never))
    if day >= EDIT:
        away = [c for c in names if any(p["state"] == "on" and p["first"] <= day + 6 and p["last"] >= day
                                        for p in w.truth.get(c, {}).values())]
        for _ in range(min(len(away), r.between(12, 18))):
            change(away.pop(r.between(0, len(away) - 1)))


def moves(w, day):
    """At the weekend before the week of day -4 some customers take another day. It counts from the Monday."""
    s, r = w.s, w.s.stream("moves")
    old_week = range(monday(-11), monday(-11) + 7)
    wanted, others = [], []
    for customer in sorted(w.people):
        old = w.people[customer]["weekday"]
        if old < 2:
            continue
        dd = old_week[0] + old
        away = w.away(customer, dd)
        before = [monday(day - 7 * n) for n in (0, 1, 2)]  # no week so far is free on the new day and not on the old one
        fits = [n for n in range(2, 6) if n != old
                and not any(w.away(customer, week + n) and not w.away(customer, week + old) for week in before)]
        if not fits:
            continue
        charged = w.db["pause_fees"].execute("SELECT 1 FROM charges WHERE customer = ? AND week = ? AND state = 'collected' "
                                             "AND id NOT IN (SELECT charge FROM credits)", (customer, s.day(old_week[0]))).fetchone()
        # first those who are home on the new day of that week: only the day that was theirs then says the fee goes back
        apart = [n for n in fits if not w.away(customer, old_week[0] + n)]
        if apart and away and charged and set(w.flags.get(customer, {})) == {"week"}:
            wanted.append((customer, apart))
        else:
            others.append((customer, fits))
    chosen = wanted[:5] + [others.pop(r.between(0, len(others) - 1)) for _ in range(30)]
    for customer, fits in chosen:
        old, new = w.people[customer]["weekday"], r.pick(fits)
        w.moved[customer] = (old, new)
        w.people[customer]["weekday"] = new
        w.db["pause_orders"].execute("UPDATE standing SET weekday = ? WHERE customer = ?", (new, customer))
        w.lines.append([s.at(day, "11:00") + 1000 * r.between(0, 6 * 3600), "pause-orders", "po-1", "INFO", "app",
                        "day moved customer=%s from=%d to=%d counts_from=%s" % (customer, old, new, s.day(monday(day + 2))), set()])


def stock_night(w, day):
    s = w.s
    lines = w.did("pause_stock", "pause-stock", "ps-1", s.at(day, "02:35"), lambda: w.code["pause_stock"].run(
        w.db["pause_stock"], w.db["pause_requests"], w.db["pause_orders"], s.day(day)))
    for line in lines:
        if line[5].startswith("basket put by"):
            w.asked.setdefault(("park", line[5].split("customer=")[1].split()[0]), []).append(line)
    held = {}
    for row in w.db["pause_stock"].execute("SELECT * FROM holds WHERE day >= ?", (s.day(day),)):
        held.setdefault((row["customer"], row["day"]), {})[row["sku"]] = row["qty"]
    for on in range(day, day + 7):
        for customer, person in w.people.items():
            if person["weekday"] != weekday(on) or customer not in w.ever:
                continue
            want = None if w.away(customer, on) else person["basket"]
            have = held.get((customer, s.day(on)))
            if have != want:
                name = "back" if w.seen_away(customer, on) != w.away(customer, on) else "basket"
                said = lines + w.asked.get(("basket", customer), []) + w.asked.get(("park", customer), [])
                w.flag(customer, name, day, None, said)
                for sku in sorted(have or ()):
                    if have[sku] != (want or {}).get(sku):
                        w.flag(customer, name, day, "%s %s %s" % (customer, s.day(on), sku), said)
                if name == "basket" and want:
                    for row in w.db["pause_stock"].execute("SELECT * FROM parked WHERE customer = ?", (customer,)):
                        w.flag(customer, name, day, "%s %s %s" % (customer, row["pause"], row["sku"]))


def hours_night(w, day):
    s = w.s
    lines = w.did("pause_hours", "pause-hours", "ph-1", s.at(day, "02:40"), lambda: w.code["pause_hours"].run(
        w.db["pause_hours"], w.db["pause_requests"], w.db["pause_orders"], s.day(day)))
    for row in w.db["pause_hours"].execute("SELECT * FROM kept WHERE day >= ?", (s.day(day),)).fetchall():
        customer, on = row["customer"], w.day_of[row["day"]]
        if customer not in w.ever:
            continue
        truly = w.away(customer, on)
        if row["state"] != ("free" if truly else "held"):
            name = "back" if w.seen_away(customer, on) != truly else "other"
            last = w.asked.get(("last", customer))
            w.flag(customer, name, day, row["id"], lines + (last[1] if name == "other" and last else []))
            if name == "other":
                for pause in sorted(w.truth.get(customer, {})):
                    w.flag(customer, name, day, pause)


def fees_night(w, day):
    s = w.s
    db = w.db["pause_fees"]
    live = "SELECT id, customer, week FROM charges WHERE state != 'dropped' AND id NOT IN (SELECT charge FROM credits)"
    before = {row["id"]: row for row in db.execute(live)}
    cents = 175 if day >= PRICE_DAY else 150
    lines = w.did("pause_fees", "pause-fees", "pf-1", s.at(day, "02:50"), lambda: w.code["pause_fees"].run(
        db, w.db["pause_requests"], w.db["pause_orders"], s.day(day), cents))
    now = {row["id"]: row for row in db.execute(live)}
    for ident, row in now.items():
        customer, week = row["customer"], w.day_of[row["week"]]
        on = week + w.wd(customer, week)
        if customer in w.ever and w.away(customer, on):
            w.flag(customer, "week", day, ident, lines)
    for ident, row in before.items():  # given back though the delivery day is a day at home
        customer, week = row["customer"], w.day_of[row["week"]]
        on = week + w.wd(customer, week)
        if ident not in now and not w.away(customer, on):
            w.flag(customer, "back" if w.seen_away(customer, on) else "week", day, ident, lines)
    if weekday(day) in (5, 6):
        week = day + 7 - weekday(day)
        charged = {row[0] for row in db.execute("SELECT customer FROM charges WHERE week = ?", (s.day(week),))}
        for customer in sorted(w.ever - charged):
            on = week + w.people[customer]["weekday"]
            if not w.away(customer, on):
                w.flag(customer, "back" if w.seen_away(customer, on) else "week", day, None)


def books_night(w, day):
    s = w.s
    db, fees = w.db["pause_books"], w.db["pause_fees"]
    lines = w.did("pause_books", "pause-books", "pb-1", s.at(day, "03:10"), lambda: w.code["pause_books"].book(
        db, fees, w.db["pause_orders"], s.day(day)))
    backs = {row["ref"]: row for row in db.execute("SELECT * FROM entries WHERE kind = 'back'")}
    for row in fees.execute("SELECT * FROM charges WHERE state = 'dropped' OR id IN (SELECT charge FROM credits) "
                            "ORDER BY id").fetchall():
        if row["id"] in backs:
            continue
        w.flag(row["customer"], "once", day, row["id"], lines, s.at(day, "03:10"))
        # what stood in its way: the entry that customer had already
        for entry in db.execute("SELECT id FROM entries WHERE kind = 'back' AND customer = ?", (row["customer"],)).fetchall():
            w.tagged.setdefault((row["customer"], entry["id"]), set()).add("once")
            w.blocked.add((row["id"], entry["id"]))
    w.did("pause_carriers", "pause-carriers", "pc-1", s.at(day, "03:20"), lambda: w.code["pause_carriers"].book(
        w.db["pause_carriers"], fees, w.db["pause_orders"], s.day(day)))


def orders_night(w, day):
    s = w.s
    db = w.db["pause_orders"]
    lines = w.did("pause_orders", "pause-orders", "po-1", s.at(day, "22:00"), lambda: w.code["pause_orders"].run(
        db, w.db["pause_requests"], s.day(day)))
    on = day + 1
    made = {row[0] for row in db.execute("SELECT customer FROM orders WHERE day = ? AND state != 'dropped'", (s.day(on),))}
    for customer in sorted(w.ever - made):
        if w.people[customer]["weekday"] != weekday(on) or w.away(customer, on):
            continue
        name = "back" if w.seen_away(customer, on) else "return"
        last = w.asked.get(("last", customer))
        ids = w.truth[customer]
        if name == "return":
            pause = last[0] if last else sorted(ids)[-1]
            w.flag(customer, name, day, pause, lines, s.at(day, "22:00"))
            for line in last[1] if last else ():
                line[6].add(name)
        else:
            pause = next(p["id"] for p in ids.values() if p["state"] == "on" and p["first"] <= on <= p["stored"])
            w.flag(customer, name, day, pause, lines, s.at(day, "22:00"))
        for row in db.execute("SELECT id FROM orders WHERE customer = ? AND day = ?", (customer, s.day(on))).fetchall():
            w.flag(customer, name, day, row["id"], (), s.at(day, "22:00"))
        w.missed.append((customer, on, name, pause))


def play(w):
    s = w.s
    for day in range(FIRST_DAY, 1):
        if day == FIRST_DAY:
            long_away(w)
            for ahead in range(2):  # the orders of the first two days, made before the records begin
                w.code["pause_orders"].make(w.db["pause_orders"], w.db["pause_requests"], s.day(day + ahead), s.day(day - 2 + ahead))
        stock_night(w, day)
        hours_night(w, day)
        fees_night(w, day)
        books_night(w, day)
        if weekday(day) == 2 and day < 0:
            w.did("pause_fees", "pause-fees", "pf-1", s.at(day, "06:00"),
                  lambda: w.code["pause_fees"].collect(w.db["pause_fees"], s.day(day)))
        if weekday(day) == 0:
            w.did("pause_books", "pause-books", "pb-1", s.at(day, "07:00"),
                  lambda: w.code["pause_books"].statement(w.db["pause_books"], s.day(day)))
        asked = messages(w, day) if day < 0 else []
        for ms, row, true in asked:
            if ms < s.at(day, "22:00"):
                take(w, ms, row, true)
        if day < 0:
            edits(w, day)
            if day == MOVE:
                moves(w, day)
            orders_night(w, day)
        for ms, row, true in asked:
            if ms >= s.at(day, "22:00"):
                take(w, ms, row, true)


def by_hand(w):
    """What the desk has put right already."""
    s, r = w.s, w.s.stream("by hand")
    number, w.now = r.between(2100, 2900), s.at(-1, "17:00")
    missed = [m for m in w.missed if m[1] <= -2]
    for customer, on, name, pause in missed[2::9][:6]:
        number += 1
        w.db["pause_orders"].execute("INSERT INTO vouchers VALUES (?, ?, ?, 500, ?, 'Sanne de Wit')",
                                     ("PV-%d" % number, customer, s.day(on), s.day(-1)))
        w.asked[("voucher", customer, on)] = "PV-%d" % number


def complaints(w):
    """The numbered list: [(text, fault or None)], each with one thing behind it at most."""
    s, used = w.s, {w.asked["long"]}  # no books line says what stood in the way of that one
    days = lambda d: s.day(d)
    pauses = {c: list(v.values()) for c, v in w.truth.items()}
    stored = {row["id"]: row for row in w.db["pause_requests"].execute("SELECT * FROM pauses")}

    def pick(rows, name, key=lambda x: x):
        for row in rows:
            customer = key(row)
            flags = set(w.flags.get(customer, {}))
            if customer not in used and flags == ({name} if name else set()):
                used.add(customer)
                return row
        raise LookupError("no customer for a report about %s" % name)

    def missed(name, test=lambda m: True):
        return pick([m for m in w.missed if m[2] == name and ("voucher", m[0], m[1]) not in w.asked and test(m)], name,
                    lambda m: m[0])

    lines = {}
    m = missed("back")
    lines["b1"] = ("%s was home again on %s, as she had said, and nothing came." % (m[0], days(m[1])), "back")
    held = {(row["customer"], row["day"]): row for row in w.db["pause_hours"].execute("SELECT * FROM kept")}
    row = pick([p for p in stored.values() if p["id"] in w.screen and p["state"] == "on"
                and held.get((p["customer"], p["last_day"])) is not None and w.day_of[p["last_day"]] >= 1
                and held[(p["customer"], p["last_day"])]["state"] == "free"
                and not w.away(p["customer"], w.day_of[p["last_day"]])], "back", lambda p: p["customer"])
    lines["b2"] = ("%s says he is back on %s and wants his box, but the driver's plan has his hour as free that day."
                   % (row["customer"], row["last_day"]), "back")
    hold = {(r[0], r[1]) for r in w.db["pause_stock"].execute("SELECT customer, day FROM holds")}
    row = pick([p for p in stored.values() if p["id"] in w.screen and p["state"] == "on"
                and 1 <= w.day_of[p["last_day"]] <= 6 and weekday(w.day_of[p["last_day"]]) == w.people[p["customer"]]["weekday"]
                and (p["customer"], p["last_day"]) not in hold and not w.away(p["customer"], w.day_of[p["last_day"]])],
               "back", lambda p: p["customer"])
    lines["b3"] = ("%s: the hall has nothing put apart for %s, the day she picked on the new screen to get a box again."
                   % (row["customer"], row["last_day"]), "back")

    ended = lambda m: stored[m[3]]["state"] == "on" and stored[m[3]]["changed"] != stored[m[3]]["made"]
    m = missed("return", lambda m: ended(m) and m[1] >= -5)
    lines["r1"] = ("%s came home early, told us so in the app in good time, and got nothing on %s." % (m[0], days(m[1])), "return")
    m = missed("return", lambda m: ended(m) and m[1] < -4)
    lines["r2"] = ("%s pressed \"I'm back\" and waited for the van on %s. No van." % (m[0], days(m[1])), "return")
    m = missed("return", lambda m: stored[m[3]]["state"] == "off")
    lines["r3"] = ("%s called the holiday off and expected the box on %s as usual. It never came." % (m[0], days(m[1])), "return")

    charged = []
    for row in w.db["pause_fees"].execute("SELECT * FROM charges WHERE state = 'collected' AND id NOT IN (SELECT charge FROM "
                                          "credits)").fetchall():
        week = w.day_of[row["week"]]
        on = week + w.wd(row["customer"], week)
        if w.away(row["customer"], on):
            charged.append((row, on))
    row, on = pick([x for x in charged if x[0]["customer"] in w.moved and x[0]["week"] == days(monday(-11))], "week",
                   lambda x: x[0]["customer"])
    lines["w1"] = ("%s was away on %s, the day her box came then, and paid for keeping the hour that week all the same."
                   % (row["customer"], days(on)), "week")
    row, on = pick([x for x in charged if x[0]["customer"] not in w.moved], "week", lambda x: x[0]["customer"])
    lines["w2"] = ("%s paid the fee for the week of %s. He was not there on his delivery day, we did not come."
                   % (row["customer"], row["week"]), "week")

    kept = [row for row in w.db["pause_hours"].execute("SELECT * FROM kept WHERE state = 'held' ORDER BY day, id")
            if w.day_of[row["day"]] >= 1 and w.away(row["customer"], w.day_of[row["day"]])]
    for key, rows in (("o1", kept), ("o2", kept[::-1])):
        row = pick(rows, "other", lambda x: x["customer"])
        lines[key] = ("%s is away over %s, made sure of it in the app, and the planner still has a driver keeping that hour."
                      % (row["customer"], row["day"]), "other")
    held = {}
    for row in w.db["pause_stock"].execute("SELECT * FROM holds ORDER BY day, customer, sku"):
        if w.day_of[row["day"]] >= 0 and not w.away(row["customer"], w.day_of[row["day"]]) \
                and w.people[row["customer"]]["basket"].get(row["sku"]) != row["qty"]:
            held.setdefault(row["customer"], row)
    rows = sorted(held.values(), key=lambda x: (x["day"], x["customer"]))
    for key, some in (("s1", rows), ("s2", rows[::-1])):
        row = pick(some, "basket", lambda x: x["customer"])
        lines[key] = ("%s changed the basket while on holiday. The hall has put %d of %s apart for %s, and that is not what "
                      "is in it." % (row["customer"], row["qty"], row["sku"], row["day"]), "basket")

    booked = {row["ref"] for row in w.db["pause_books"].execute("SELECT ref FROM entries WHERE kind = 'back'")}
    lost = [row for row in w.db["pause_fees"].execute("SELECT * FROM charges WHERE state = 'dropped' OR id IN "
                                                      "(SELECT charge FROM credits) ORDER BY id") if row["id"] not in booked]
    for key, some in (("l1", lost), ("l2", lost[::-1])):
        row = pick(some, "once", lambda x: x["customer"])
        lines[key] = ("Shop in %s: %s tells us the fee for the week of %s went back. None of our statements takes it off."
                      % (w.people[row["customer"]]["shop"].capitalize(), row["customer"], row["week"]), "once")

    none = sorted(w.ever)
    r = s.stream("fine")
    r_names = [none.pop(r.between(0, len(none) - 1)) for _ in range(len(none))]

    def fine(test):
        for customer in r_names:
            if customer not in used and customer not in w.flags and customer not in w.moved:
                found = test(customer)
                if found is not None:
                    used.add(customer)
                    return customer, found
        raise LookupError("no customer with nothing wrong")

    delivered = {(row["customer"], w.day_of[row["day"]]) for row in w.db["pause_orders"].execute(
        "SELECT customer, day FROM orders WHERE state != 'dropped'")}
    wd = lambda c: w.people[c]["weekday"]
    after = lambda p, d: w.day_of[s.stamp(p)[:10]] == d and p >= s.at(d, "22:00")

    def paused_late(c):
        for p in pauses[c]:
            row = stored[p["id"]]
            if row["made"] == days(p["first"] - 1) and row["changed"][11:13] >= "22" and weekday(p["first"]) == wd(c) \
                    and (c, p["first"]) in delivered and p["first"] < 0:
                return p["first"]

    def back_late(c):
        for p in pauses[c]:
            on = w.day_of[stored[p["id"]]["changed"][:10]] + 1
            if p.get("changed") and after(p["changed"], on - 1) and weekday(on) == wd(c) and p["last"] < on <= 0 \
                    and stored[p["id"]]["state"] == "on" and (c, on) not in delivered and len(pauses[c]) == 1:
                return on

    charges = {}
    for row in w.db["pause_fees"].execute("SELECT * FROM charges"):
        charges.setdefault(row["customer"], {})[w.day_of[row["week"]]] = row

    def part_week(c):
        row = charges.get(c, {}).get(monday(-4))
        if row and row["state"] == "collected" and any(
                p["state"] == "on" and p["first"] > monday(-4) + wd(c) and p["first"] < monday(-4) + 7 for p in pauses[c]):
            return row["week"]

    def dearer(c):
        mine = charges.get(c, {})
        if monday(3) not in mine and monday(-4) in mine and monday(-11) in mine and mine[monday(-4)]["cents"] == 175 \
                and mine[monday(-4)]["state"] == "collected":
            return mine[monday(-4)]["week"]

    def still_away(c):
        for p in pauses[c]:
            for on in range(max(p["first"], -9), min(p["last"], 0) + 1):
                if p["state"] == "on" and weekday(on) == wd(c) and (c, on) not in delivered:
                    return on

    books = {}
    for row in w.db["pause_books"].execute("SELECT * FROM entries"):
        books.setdefault(row["customer"], []).append(row)

    def both(c):
        for row in books.get(c, ()):
            if row["kind"] == "back" and monday(w.day_of[row["day"]]) in (monday(-11), monday(-18)):
                return s.day(monday(w.day_of[row["day"]]))

    c, d = fine(paused_late)
    lines["n1"] = ("%s is angry: he had paused, and still a box was on the step on %s." % (c, days(d)), None)
    c, d = fine(dearer)
    lines["n2"] = ("%s paid 1.75 for keeping her hour in the week of %s and says it was always 1.50." % (c, d), None)
    c, d = fine(back_late)
    lines["n3"] = ("%s says she was home on %s and had let us know, but nothing came." % (c, days(d)), None)
    c, d = fine(part_week)
    lines["n4"] = ("%s is on holiday the rest of the week of %s and asks why the full fee was taken." % (c, d), None)
    c, d = fine(still_away)
    lines["n5"] = ("%s: no delivery on %s and he wants to know why." % (c, days(d)), None)
    c, d = fine(both)
    lines["n6"] = ("Shop in %s: our statement for the week of %s has money going back to %s. Is that right?"
                   % (w.people[c]["shop"].capitalize(), d, c), None)
    order = ("b1", "n2", "r1", "w1", "o1", "n1", "l1", "b2", "s1", "r2", "n4", "w2", "b3", "n3", "l2", "o2", "r3", "n6", "s2",
             "n5")
    return [lines[key] for key in order]


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2690, "bug", "open", s.at(-2, "09:40"), "Holiday pauses: what customers and shops tell us",
             "One list, so that nothing gets lost. A customer is a number here.\n\n" + listed,
             [("Joris Feenstra", s.at(-2, "11:15"),
               "Look at the price. A kept hour is 1.75 since last week (pause-fees 1.2.0), and these started to come in right "
               "after. I would take that release out."),
              ("Sanne de Wit", s.at(-1, "09:05"),
               "I think it is Tilburg. Half of the people I speak to are in Breda or Venlo, and they moved to the new hall."),
              ("Sanne de Wit", s.at(-1, "16:20"), "That is 20. They are not all the same thing, and some may be how it should "
               "be. Whoever takes this, I need to tell each of them what it was.")], links=(2698, 2697))
    s.ticket(2691, "task", "done", s.at(-20, "10:00"), "Pause any days you like",
             "Customers want a long weekend off. From app 2.8 the pause screen takes any days, no longer only whole weeks.",
             [("Mirela Dobre", s.at(ANY_DAYS, "08:10"), "Out in the app stores this morning.")])
    s.ticket(2692, "task", "done", s.at(-18, "11:20"), "Plan your holidays for the year",
             "Somebody with three holidays wants to put in all three: an account can have more than one pause. And whoever "
             "comes home early can say \"I'm back\", or call a planned one off, without phoning the desk.",
             [("Mirela Dobre", s.at(SEVERAL, "08:30"), "More than one pause is on."),
              ("Mirela Dobre", s.at(EARLY, "08:30"), "\"I'm back\" and \"call off\" are on too. The desk is happy.")])
    s.ticket(2693, "task", "done", s.at(-15, "14:00"), "Friendlier pause screen",
             "The old one asked for the last day away, and people got that wrong all the time. The new one asks \"When shall we "
             "deliver again?\", the first day back, and sends that day as `until`. App 3.0.",
             [("Mirela Dobre", s.at(SCREEN, "08:00"), "3.0 is rolling out. Not everybody updates at once.")])
    s.ticket(2694, "task", "done", s.at(-14, "09:30"), "Change the basket while you are away",
             "So the first box home is what you want: the basket stays open while a customer is away.",
             [("Mirela Dobre", s.at(EDIT, "07:50"), "Switched on.")])
    s.ticket(2695, "task", "done", s.at(-10, "15:10"), "The desk can put in a pause afterwards",
             "Some people only phone when they are home again. The desk can now enter a pause after the fact, and they get the "
             "fee back.",
             [("Sanne de Wit", s.at(DESK_BACK, "08:45"), "Using it from today.")])
    s.ticket(2696, "task", "done", s.on("2026-02-03T09:10"), "The night jobs do the same work over and over",
             "Orders are made a week ahead every night, and the hours look at every row again.",
             [("Mirela Dobre", s.on("2026-02-05T14:00"), "Orders go two days ahead now. Nothing changes that late: who is away "
               "is away until the pause is over."),
              ("Sander Kuipers", s.on("2026-02-09T10:40"), "A pause takes whole weeks, Monday to Sunday, so one look per week "
               "does it for the fees."),
              ("Sander Kuipers", s.on("2026-02-13T09:00"), "Hours only look at the pauses that changed. A customer has one pause "
               "at a time.")])
    s.ticket(2697, "task", "done", s.at(-24, "13:00"), "A kept hour goes to 1.75",
             "Agreed with the shops. A charge that is made keeps its price.",
             [("Sander Kuipers", s.at(PRICE_DAY, "10:30"), "Out.")])
    s.ticket(2698, "task", "open", s.at(-12, "09:00"), "Brandts and the Tilburg hall",
             "Breda and Venlo are driven from Tilburg by Brandts, on the same terms as Veldhof has for the other hall.",
             [("Noor Haddou", s.at(-1, "14:30"), "Veldhof and Brandts both say that not every fee we gave back has come off "
               "their account. I want that right before the invoice of 1 July goes out.")])
    s.ticket(2699, "task", "open", s.at(-6, "11:00"), "Holiday pauses in the quarterly figures",
             "On %s I take the pauses, the fees, the books, the kept hours and the held goods out of the stores, as they stand "
             "then. What a customer or a shop is still owed for a delivery or a fee has to be in there by then." % s.day(5))


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("pause-requests", CO, "1.0.0", FIRST, "Mirela Dobre", -70, -69)
    out("pause-orders", CO, "1.0.0", "orders: a delivery every week", "Mirela Dobre", -66, -65)
    out("pause-fees", SW, "1.0.0", "fees: the kept hour", "Sander Kuipers", -63, -62)
    out("pause-hours", SW, "1.0.0", "hours: keep the hour of a standing order", "Sander Kuipers", -59, -58)
    out("pause-stock", SW, "1.0.0", "stock: hold what a standing order needs", "Sander Kuipers", -56, -55)
    out("pause-books", LS, "1.0.0", "books: the kept hour fees of the shops", "Noor Haddou", -55, -54)
    out("pause-carriers", LS, "1.0.0", "carriers: their share of a kept hour", "Noor Haddou", -50, -49)
    out("pause-requests", CO, "1.1.0", CALL_OFF, "Mirela Dobre", -45, -44)
    out("pause-orders", CO, "1.1.0", AHEAD, "Mirela Dobre", -42, -41)
    out("pause-fees", SW, "1.1.0", MONDAY, "Sander Kuipers", -38, -37)
    out("pause-hours", SW, "1.1.0", CHANGED, "Sander Kuipers", -35, -34)
    out("pause-stock", SW, "1.1.0", PARK, "Sander Kuipers", -32, -31)
    out("pause-books", LS, "1.1.0", ONCE, "Noor Haddou", -31, -30)
    out("pause-carriers", LS, "1.1.0", SAME, "Noor Haddou", -31, -30)
    out("pause-fees", SW, "1.2.0", PRICE, "Sander Kuipers", -10, PRICE_DAY, "price-release")
    for job, env in (("pause-orders", "staging"), ("pause-orders", "prod")):
        s.setting(job, env, s.at(-30, "09:00"), "cutoff", "22:00", "Mirela Dobre", "the hall starts picking after that")


def background(s):
    hosts = (("pq-1", "pause-requests"), ("po-1", "pause-orders"), ("pf-1", "pause-fees"), ("ph-1", "pause-hours"),
             ("ps-1", "pause-stock"), ("pb-1", "pause-books"), ("pc-1", "pause-carriers"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 5):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(5, 12)):
            s.log("pause-requests", "pq-1", s.at(day, "07:00") + r.between(0, 14 * HOUR), "WARN", "inbox",
                  "inbox slow seconds=%d" % r.between(5, 90))


FAULTS = ("back", "return", "week", "other", "basket", "once")


def evidence(w):
    """Whatever else shows a spoiled record: the entries both accounts have of a spoiled fee, the lines that name a
    spoiled record, also those of before it went wrong, and the pause that says a customer is away on a day whose fee
    still stands."""
    fees = w.db["pause_fees"]
    charges = {row["id"]: row for row in fees.execute("SELECT * FROM charges")}
    for module in ("pause_books", "pause_carriers"):
        for row in w.db[module].execute("SELECT id, ref FROM entries").fetchall():
            charge = charges[row["ref"]]
            names = w.tagged.get((charge["customer"], charge["id"]), set()) - {"once"}
            if names:
                w.tagged.setdefault((charge["customer"], row["id"]), set()).update(names)
                w.tags_more.setdefault(row["id"], set()).update(name + "-entry-rec" for name in names)
    named = {}  # (what a line calls it, component) of each spoiled record: the faults
    for (customer, ident), names in w.tagged.items():
        key = ident.split()
        if len(key) == 3:  # a hold or what was put by
            named.setdefault((key[0], key[1], "stock"), set()).update(names)
            continue
        for kind, components in (("PS-", ("requests",)), ("SO-", ("orders",)), ("KH-", ("hours",)),
                                 ("KF-", ("fees", "books", "carriers")), ("PB-", ("books",)), ("PK-", ("carriers",))):
            if ident.startswith(kind):
                for component in components:
                    named.setdefault((ident, component), set()).update(names - {"once"} if component == "carriers" else names)
    credited = {row[0] for row in fees.execute("SELECT charge FROM credits")}
    stands = {ident for (_, ident), names in w.tagged.items() if "week" in names and ident in charges
              and charges[ident]["state"] != "dropped" and ident not in credited}
    for ident in sorted(stands):
        row = charges[ident]
        week = w.day_of[row["week"]]
        on = week + w.wd(row["customer"], week)
        for pause in w.truth.get(row["customer"], {}).values():
            if pause["state"] == "on" and pause["first"] <= on <= pause["last"]:
                for line in w.asked.get(("lines", pause["id"]), ()):
                    if line[5].startswith("pause taken"):
                        line[6].update(("week", "week-away-line"))
    for line in w.lines:
        found = []
        for key in re.findall(r"(?:pause|order|charge|ref|kept|entry)=(\S+)", line[5]):
            found.append((key, line[4]))
        goods = re.search(r"customer=(\S+) day=(\S+)", line[5])
        if goods and line[4] == "stock":
            found.append((goods[1], goods[2], "stock"))
        put_by = re.search(r"put by pause=(\S+) customer=(\S+)", line[5])
        if put_by:
            found.append((put_by[2], put_by[1], "stock"))
        for key in found:
            for name in named.get(key, set()) - line[6]:
                line[6].update((name, name + "-named-line"))
                if name == "week" and key[0] in stands and line[5].startswith("fee charged"):
                    line[6].add("week-stands-line")
    for ident in stands:
        w.tags_more.setdefault(ident, set()).add("week-stands-rec")


def emit(w):
    """The log lines and the tags of the records, once all is known."""
    s = w.s
    release, born = s.at(PRICE_DAY, "10:15"), w.born()
    whose = {row["id"]: row["customer"] for row in w.db["pause_fees"].execute("SELECT id, customer FROM charges")}
    for module in ("pause_books", "pause_carriers"):
        for row in w.db[module].execute("SELECT id, ref FROM entries"):
            whose[row["id"]] = whose[row["ref"]]
    for charge, entry in w.blocked:  # the fee that stayed out of the books, how it came in, and what stood in its way
        for row in w.db["pause_books"].execute("SELECT id, customer FROM entries WHERE ref = ? AND kind = 'fee'",
                                               (charge,)).fetchall():
            w.tagged.setdefault((row["customer"], row["id"]), set()).add("once")
    missing = {charge for charge, _ in w.blocked}
    evidence(w)
    wrong = {ident for _, ident in w.tagged}
    right = {row["id"] for row in w.db["pause_fees"].execute("SELECT id FROM charges WHERE cents = 175")} - wrong
    for line in w.lines:
        found = re.search(r"(?:charge=|ref=)(KF-\d+)", line[5])
        for _, entry in w.blocked:
            if "entry=%s " % entry in line[5]:
                line[6].add("once")
        if found and found[1] in missing and (line[5].startswith(("fee charged", "fee dropped", "fee credited"))
                                              or (line[4] == "books" and "kind=fee " in line[5])):
            line[6].add("once")
        if found and found[1] in right and line[5].startswith("fee charged"):
            line[6].add("price-right")
    for ident in sorted(right):
        s.mark(ident, "price-right")
    for ms, job, host, level, component, message, tags in sorted(w.lines, key=lambda line: (line[0], line[1], line[5])):
        extra = {name + "-line" for name in tags if name in FAULTS}
        for name in tags:
            if ms < release:
                extra.add("before-price")
            found = re.search(r"(?:customer=|ref=|entry=)(\S+)", message)
            customer = found and whose.get(found[1], found[1])
            if customer and w.people[customer]["hall"] == "utrecht":
                extra.add("not-tilburg")
        s.log(job, host, ms, level, component, message, *sorted(tags | extra))
    for (customer, ident), names in sorted(w.tagged.items()):
        extra = set()
        if w.people[customer]["hall"] == "utrecht":
            extra.add("not-tilburg")
        if born.get(ident, release) < release:
            extra.add("before-price")
        extra |= {name + "-rec" for name in names if name in FAULTS}
        s.mark(ident, *sorted(names | extra | w.tags_more.get(ident, set())))


def sheets(w):
    s = w.s
    s.sheet("screen", "pause,until\n" + "".join("%s,%s\n" % (pause, until) for pause, (_, until) in sorted(w.screen.items())))
    s.sheet("days", "customer,until,weekday\n" + "".join(
        "%s,%s,%d\n" % (customer, s.day(monday(MOVE + 2)), old) for customer, (old, _) in sorted(w.moved.items())))
    s.sheet("truth", "pause,customer,first,last\n" + "".join(
        "%s,%s,%s,%s\n" % (p["id"], customer, s.day(p["first"]), s.day(p["last"]))
        for customer, mine in sorted(w.truth.items()) for p in mine.values() if p["state"] == "on"))
    s.sheet("due", "customer,day\n" + "".join(
        "%s,%s\n" % pair for pair in sorted({(customer, s.day(on)) for customer, on, _, _ in w.missed if on <= 0})))


# the days test_long.py --days finds in the records of a fault that are not its first day
_OVER = "a row of the held goods of a day long over, of a customer the fault reaches later: it was right"
_ASKED = "the day a pause was asked for or starts: nothing is wrong on it"
_LATER = "a later record of a customer whose first wrong record is older"
_CHARGED = "the day a fee was charged, or its week: the fee was right when it was made"
_MADE = "the day a row of the fault's evidence was written, before the fault touched it"
_ABOUT = "a day a row is about (its week, or a day of a pause), not a day it became wrong"
_PUT_BY = "the basket is put by that night, as the page says"
NOT_SINCE = {
    "back": {-21: _OVER, -13: _MADE, -11: _ABOUT, -8: _LATER, -7: _LATER, -6: _LATER, -4: _LATER},
    "return": {-21: _OVER, -18: _ASKED, -13: _ASKED, -12: _ASKED},
    "week": {-21: _OVER, -20: _CHARGED, -18: _CHARGED, -13: _CHARGED, -6: _LATER},
    "other": {-21: _OVER, -20: _ASKED, -14: _ABOUT, -13: _ASKED, -12: _ABOUT, -11: _ASKED,
              -8: _LATER, -4: _ABOUT},
    "basket": {-13: _PUT_BY},
    "once": {-24: "the fee that went back before the records begin: its entry is right", -21: _OVER, -20: _MADE,
             -18: _ABOUT, -13: _MADE},
}


def check(w, lines):
    """What the key and the repair rely on, checked on every world that is built."""
    fees = w.db["pause_fees"]
    if not any(fees.execute("SELECT 1 FROM charges WHERE customer = ? AND week = ? AND state = 'collected' AND id NOT IN "
                            "(SELECT charge FROM credits)", (customer, w.s.day(monday(-11)))).fetchone()
               and w.away(customer, monday(-11) + old) and not w.away(customer, monday(-11) + new)
               for customer, (old, new) in w.moved.items()):
        raise AssertionError("no fee that needs the day a customer had before")
    books = w.db["pause_books"]
    booked = {row[0] for row in books.execute("SELECT ref FROM entries WHERE kind = 'back'")}
    lacking = [row["customer"] for row in fees.execute("SELECT * FROM charges WHERE state = 'dropped' OR id IN "
                                                       "(SELECT charge FROM credits)") if row["id"] not in booked]
    if not any(lacking.count(customer) >= 3 for customer in set(lacking)):
        raise AssertionError("no customer with three backs that the books lack")
    for text, behind in lines:
        (customer,) = re.findall(r"C-\d+", text)
        if set(w.flags.get(customer, {})) != ({behind} if behind else set()):
            raise AssertionError("the report on %s has %s behind it" % (customer, sorted(w.flags.get(customer, {}))))
    for customer, on, _, _ in w.missed:  # nobody missed a box and then said, after 22:00, to be away that day
        for row in w.db["pause_requests"].execute("SELECT * FROM pauses WHERE customer = ? AND state = 'on' AND first_day <= ? "
                                                  "AND last_day >= ?", (customer, w.s.day(on), w.s.day(on))):
            if row["changed"] >= w.s.stamp(w.s.at(on - 1, "22:00")):
                raise LookupError("a miss that the evening does not settle: %s" % customer)


def build(s):
    w = World(s)
    people(w)
    play(w)
    # who turned out to be away that day after all, by a pause put in later, is owed nothing
    w.missed = [m for m in w.missed if not w.away(m[0], m[1])]
    by_hand(w)
    lines = complaints(w)
    check(w, lines)
    background(s)
    emit(w)
    for conn in w.db.values():
        conn.commit()
    tracker(s, lines)
    releases(s)
    sheets(w)
    first = lambda name: min(found[name] for found in w.flags.values() if name in found)
    faults = (("back", (CO, FIRST, [_TAKE])), ("return", (CO, AHEAD, [_ORDERS])), ("week", (SW, MONDAY, [_FEES])),
              ("other", (SW, CHANGED, [_HOURS])), ("basket", (SW, PARK, [_STOCK])), ("once", (LS, ONCE, [_BOOK])))
    for name, cause in faults:
        day = first(name)
        s.fault(name, cause, (s.day(day), s.day(day + 1)) if name == "return" else s.day(day), (name + "-rec", name + "-line"))
    # no customer behind a report with nothing wrong has a wrong record
    s.lead("price", "the new price of a kept hour, release 1.2.0 of pause-fees", r"price|1\.75|1\.2\.0|2697|week_cents",
           ["before-price", "price-release", "price-right"])
    s.lead("tilburg", "the move to the Tilburg hall, HB-2698", r"tilburg|\bhall\b|2698", ["not-tilburg"])
    s.neighbour(LS, SAME)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)
