"""Five faults behind one list of complaints about what the halls have in their bins. Since day -11 sealed cases are not
opened for the count, and the number of cases a counter keys is taken for pieces; which label was scanned is only in the log
lines. Since day -10 big differences are counted a second time, and both lines are booked. Since day -9 orders are taken until
midnight, and the close sets the stock to what is in the bin with what the pickers still have to take out of it. Since day -8
a picker fetches the rest from a second bin, and the money goes back all the same. Since day -7 small goods of two shops share
a bin, and a loss gets the price of what stands there first. The new handhelds and the new release of the reorder job are the
false leads.

What the released code, replayed over the records, makes again row for row: the count lines and their diffs, the receipts and
the shelf, the entries, refunds, proposals, figures and rent. Not replayed, because no code of the pack makes them: the stock,
which orders and put-away goods move as well, the statements, and what a send or a person changed afterwards."""
CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "bin_counts", "bin-counts", "takes the counts of the bins and keeps what can be sold of each"),
    (CO, "bin_receipts", "bin-receipts", "takes what comes in and puts it away in the bins"),
    (SW, "bin_shorts", "bin-shorts", "gives money back for what was not in the bin"),
    (SW, "bin_reorder", "bin-reorder", "proposes orders to suppliers for low bins"),
    (SW, "bin_rent", "bin-rent", "charges the shops the rent of the bins"),
    (LS, "bin_writeoffs", "bin-writeoffs", "books the losses and finds of the counts, with a statement each week"),
    (LS, "bin_accuracy", "bin-accuracy", "counts the lines the counters scan"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_TAKE, _CLOSE = "checkout_api/bin_counts/take.py", "checkout_api/bin_counts/close.py"
_GOODS = "checkout_api/bin_receipts/goods.py"
_SHORTS, _ORDER = "settlement_worker/bin_shorts/run.py", "settlement_worker/bin_reorder/propose.py"
_BOOK = "ledger_service/bin_writeoffs/book.py"
CASES = "counts: a case label is the same goods"
CLOSE = "counts: the close of the night"
PRICE = "writeoffs: the price of what stands in the bin"
EVERY = "writeoffs: every line is booked, none is left out"
SHORTS = "shorts: money back for what was not there"
IN = "goods in: a case label is the same goods"
HALLS = "reorder: the proposals hall by hall"
HANDHELD = "counts: the log line names the handheld"

COMMITS = [
    (CO, "2026-01-12T10:15", "Mirela Dobre", CLOSE, _files(CO, "bin_counts", "take", "close", "__main__")),
    (CO, "2026-01-15T14:40", "Mirela Dobre", "goods in: what a truck brings goes to its bin",
     _files(CO, "bin_receipts", "goods", "__main__")),
    (SW, "2026-01-19T11:20", "Sander Kuipers", SHORTS,
     _files(SW, "bin_shorts", "run", "__main__")),
    (SW, "2026-01-22T09:35", "Sander Kuipers", "reorder: proposals for low bins",
     _files(SW, "bin_reorder", "propose", "__main__")),
    (LS, "2026-01-27T15:05", "Noor Haddou", "writeoffs: losses and finds on the account of the shop",
     _files(LS, "bin_writeoffs", "book", "__main__")),
    (SW, "2026-02-02T10:50", "Sander Kuipers", "rent: a bin is one rent, whoever stands in it",
     _files(SW, "bin_rent", "charge", "__main__") + ["config/bin_rent.json"]),
    (LS, "2026-02-05T13:25", "Noor Haddou", "accuracy: the lines of each hall", _files(LS, "bin_accuracy", "figures", "__main__")),
    (CO, "2026-02-10T16:10", "Mirela Dobre", CASES, [
        (_TAKE, "SELECT sku FROM labels WHERE code = ? AND units = 1", "SELECT sku FROM labels WHERE code = ?"),
        ("tests/test_bin_counts.py", "    def test_a_label_nobody_knows",
         "    def test_a_case_label_names_the_same_goods(self):\n"
         "        self.assertEqual(self.line(\"BC-1\", 8, label=\"871002\"), \"BC-1\")\n"
         "        self.assertEqual(self.conn.execute(\"SELECT sku FROM counts\").fetchone()[0], \"SKU-1\")\n\n"
         "    def test_a_label_nobody_knows"),
    ]),
    (LS, "2026-02-17T11:40", "Noor Haddou", PRICE, [
        (_BOOK, '    """The price line of the goods of a count line."""\n'
                '    return conn.execute("SELECT * FROM prices WHERE sku = ?", (row["sku"],)).fetchone()\n',
         '    """The price line of the goods of a count line, by its bin: goods that were given a new number have none of\n'
         '    their own for a while."""\n'
         '    goods = conn.execute("SELECT sku FROM places WHERE hall = ? AND bin = ? ORDER BY rowid LIMIT 1",\n'
         '                         (row["hall"], row["bin"])).fetchone()\n'
         '    return conn.execute("SELECT * FROM prices WHERE sku = ?", (goods["sku"],)).fetchone()\n'),
        ("tests/test_bin_writeoffs.py", "    def test_no_difference_no_entry",
         "    def test_goods_with_a_new_number(self):\n"
         "        self.line(\"BC-1\", \"A-02\", \"SKU-9\", -1)\n"
         "        book.run(self.conn, \"2026-01-21\")\n"
         "        self.assertEqual(self.booked(), [(\"breda\", \"BC-1\", -1, -250)])\n\n"
         "    def test_no_difference_no_entry"),
    ]),
    (CO, "2026-02-20T09:30", "Mirela Dobre", IN, [
        (_GOODS, "SELECT sku FROM labels WHERE code = ? AND units = 1", "SELECT sku FROM labels WHERE code = ?"),
    ]),
    (LS, "2026-02-24T14:15", "Noor Haddou", EVERY, [
        (_BOOK, '"""The lines of before day that differ and have no entry. One line for a bin and a round."""\n',
         '"""The lines of before day that differ and have no entry."""\n'),
        (_BOOK, '    return conn.execute("SELECT * FROM incoming WHERE at < ? AND diff != 0 AND line NOT IN (SELECT line FROM entries) "\n'
                '                        "AND line IN (SELECT line FROM (SELECT line, MAX(at) FROM incoming GROUP BY round, hall, bin)) "\n'
                '                        "ORDER BY at, line", (day,)).fetchall()\n',
         '    return conn.execute("SELECT * FROM incoming WHERE at < ? AND diff != 0 AND line NOT IN (SELECT line FROM entries) "\n'
         '                        "ORDER BY at, line", (day,)).fetchall()\n'),
        ("tests/test_bin_writeoffs.py", "    def test_no_difference_no_entry",
         "    def test_a_bin_that_changed_goods_in_a_round_has_two_lines(self):\n"
         "        self.line(\"BC-1\", \"A-01\", \"SKU-1\", -1)\n"
         "        self.line(\"BC-2\", \"A-01\", \"SKU-2\", -1)\n"
         "        self.assertEqual(len(book.run(self.conn, \"2026-01-21\")), 2)\n\n"
         "    def test_no_difference_no_entry"),
    ]),
    (SW, "2026-02-27T10:05", "Sander Kuipers", "shorts: a test for two lines of the same goods", [
        ("tests/test_bin_shorts.py", "\n\nif __name__",
         "\n    def test_two_lines_of_the_same_goods(self):\n"
         "        self.pick(\"PK-1\", 1, 0)\n"
         "        self.pick(\"PK-2\", 2, 1)\n"
         "        self.assertEqual(len(run.run(self.conn, \"2026-01-21\")), 2)\n"
         "\n\nif __name__"),
    ]),
    (SW, "2026-03-04T15:30", "Sander Kuipers", "shorts: what the bank does with the file", [
        ("docs/bin_shorts.md", "## Putting a refund right\n",
         '## The bank file\n'
         '\n'
         'The send of Tuesday and Friday takes every open refund with it, whatever day it was made. The bank books them on the\n'
         'accounts the orders were paid from. A refund cannot be called back from the bank once the file is there; an account\n'
         'that is closed sends it back after a week or so, and customer service pays that one by hand, without a row here.\n'
         '\n'
         '## Putting a refund right\n'),
    ]),
    (SW, "2026-03-06T11:45", "Sander Kuipers", HALLS, [
        (_ORDER, 'ORDER BY l.line", (day,))', 'ORDER BY l.hall, l.bin, l.line", (day,))'),
    ]),
    (CO, "2026-03-10T10:20", "Mirela Dobre", HANDHELD, [
        (_TAKE, 'log.info("count line taken line=%s hall=%s bin=%s label=%s qty=%d", message["line"], message["hall"], message["bin"],\n'
                '             message["label"], message["qty"])',
         'log.info("count line taken line=%s hall=%s bin=%s label=%s qty=%d device=%s", message["line"], message["hall"],\n'
         '             message["bin"], message["label"], message["qty"], message.get("device", "-"))'),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "negative", "too much", "incorrect")
GIVEAWAY = (r"FROM labels WHERE code = \?\"", r"case label is the same goods", r"set_free\(conn, key, row\[.qty.\]\)",
            r"FROM places WHERE hall = \? AND bin = \? ORDER BY rowid LIMIT 1\",$", r"price of what stands in the bin",
            r"every line is booked", r"diff != 0 AND line NOT IN \(SELECT line FROM entries\) \"$",
            r"p\.id NOT IN \(SELECT pick FROM refunds\)")
SOURCES = {
    "cause": [("HB-2550", r"(?m)^\s*20\. "), ("checkout-api/docs/bin_counts.md", r"scan the label and key how many"),
              ("HB-2551", r"keys how many cases"), ("logs:bin-counts", r"count line taken .* label="),
              ("HB-2552", r"until midnight"), ("checkout-api/docs/bin_counts.md", r"pickers start at 05:00"),
              ("HB-2553", r"second bin"), ("settlement-worker/docs/bin_shorts.md", r"what an order line did not get"),
              ("HB-2554", r"counted again"), ("HB-2555", r"two shops"),
              ("ledger-service/docs/bin_writeoffs.md", r"at what it paid for them")],
    "repair": [("HB-2556", r"as they stand"), ("checkout-api/docs/bin_counts.md", r"## Putting a count right"),
               ("checkout-api/docs/bin_counts.md", r"have to be put right as well"),
               ("ledger-service/docs/bin_writeoffs.md", r"## Putting an entry right"),
               ("ledger-service/docs/bin_writeoffs.md", r"nothing tells this store"),
               ("settlement-worker/docs/bin_shorts.md", r"## Putting a refund right"),
               ("settlement-worker/docs/bin_reorder.md", r"## Putting a proposal right"), ("HB-2559", r"by hand"),
               ("logs:bin-counts", r"label=")],
    "sibling": [("HB-2557", r"sealed cases"), ("checkout-api/docs/bin_receipts.md", r"is what goes into the bin, in pieces"),
                ("records:checkout-api/bin_receipts", r"'GI-"), ("logs:bin-receipts", r"goods taken .* label="),
                ("settlement-worker/docs/bin_rent.md", r"it is one bin")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2550", r"handhelds"),
               ("HB-2550", r"reorder")],
}
REPAIRS = {"bin_counts": ("counts", "stock"), "bin_writeoffs": ("entries", "incoming"),
           "bin_shorts": ("refunds", "forgiven"), "bin_reorder": ("proposals", "cancels", "lows"),
           "bin_receipts": ("receipts", "shelf")}
NIGHTLY = [(CO, "01:00", "python3 -m checkout_api.bin_counts --store {bin_counts} close --day {today}"),
           (LS, "02:30", "python3 -m ledger_service.bin_writeoffs --store {bin_writeoffs} book --day {tomorrow}"),
           (SW, "03:00", "python3 -m settlement_worker.bin_reorder --store {bin_reorder} propose --day {tomorrow}"),
           (LS, "03:30", "python3 -m ledger_service.bin_accuracy --store {bin_accuracy} run --day {today}"),
           (CO, "05:00", "python3 -m checkout_api.bin_receipts --store {bin_receipts} put --day {today}"),
           (SW, "12:30", "python3 -m settlement_worker.bin_shorts --store {bin_shorts} run --day {tomorrow}")]
OTHER_HOURS = ("06:00", "07:00", "18:00")  # the rent, the statements and the suppliers on a Monday, the money on its way

_REC, _CO, _LS = "../records", "../checkout-api", "../ledger-service"


def _ask(store, sql):
    return 'sqlite3 -list %s/%s.db "%s"' % (_REC, store, sql)


def _by(repo, path, subject, name):
    """The two steps from a file to the commit that brought its fault: which commits touched it, and what the one did."""
    return [("git -C %s log --format='%%h %%s' -- %s" % (repo, path), r"(?m)^(?P<%s>\w+) %s" % (name, subject)),
            ("git -C %s show {%s}" % (repo, name), r"(?m)^[-+] ")]


_COUNTS, _BOOKS = "checkout-api/bin_counts", "ledger-service/bin_writeoffs"
_SHORT, _SUPPLY = "settlement-worker/bin_shorts", "settlement-worker/bin_reorder"
TRAIL = [
    ("../bin/tkt show HB-2550", r"(?s)linked: (?P<figures>HB-\d+), (?P<hand>HB-\d+).*?^ *1\. .*?bin (?P<cbin>[A-Z]-\d+) in "
     r"(?P<chall>\w+).*?^ *4\. .*?Order (?P<late>\w+).*?^ *7\. .*?of (?P<twice>SKU-\d+).*?^ *9\. .*?of (?P<other>SKU-\d+).*?"
     r"^ *11\. .*?Order (?P<found>\w+)"),
    ("../bin/tkt show {figures}", r"as they stand"),
    ("../bin/tkt show {hand}", r"by hand"),
    ("../bin/tkt search sealed", r"(?P<sealed>HB-2551)"),
    ("../bin/tkt show {sealed}", r"how many cases"),
    ("cat %s/docs/bin_counts.md" % _CO, r"## Putting a count right"),
    (_ask(_COUNTS, "SELECT line, sku, qty, book, substr(at, 1, 10) FROM counts WHERE bin = '{cbin}' AND hall = "
          "lower(substr('{chall}', 1, 3)) ORDER BY at DESC LIMIT 1"), r"^(?P<cline>BC-\d+)\|(?P<csku>SKU-\d+)\|\d+\|\d+\|"),
    ("../bin/logs bin-counts --grep 'line={cline} '", r"label=(?P<code>\d+)"),
    (_ask(_COUNTS, "SELECT sku, units FROM labels WHERE code = '{code}'"), r"^(?P<asku>SKU-\d+)\|(6|12|24)$"),
    (_ask(_COUNTS, "SELECT hall, bin, free FROM stock WHERE sku = '{asku}'"), r"^\w+\|[A-Z]-\d+\|\d+$")] + _by(_CO, _TAKE, CASES, "cases") + [
    ("../bin/tkt search midnight", r"(?P<night>HB-2552)"),
    (_ask(_SHORT, "SELECT sku, bin, substr(at, 1, 10), hall FROM picks WHERE order_no = '{late}' AND picked < wanted"),
     r"^(?P<lsku>SKU-\d+)\|(?P<lbin>[A-Z]-\d+)\|(?P<lday>[\d-]+)\|(?P<lhall>\w+)"),
    (_ask(_COUNTS, "SELECT line, at, book, qty FROM counts WHERE sku = '{lsku}' AND hall = '{lhall}' AND at < '{lday}' "
          "ORDER BY at DESC LIMIT 1"), r"^(?P<hline>BC-\d+)\|(?P<hat>[\d-]+)T"),
    (_ask(_COUNTS, "SELECT order_no, qty, placed_at, picked_at FROM holds WHERE sku = '{lsku}' AND hall = '{lhall}' AND "
          "placed_at LIKE '{hat}%' AND picked_at > placed_at"), r"^\w+\|\d+\|"),
    ("cat %s/%s" % (_CO, _CLOSE), r"set_free"),
    ("../bin/tkt search dear second", r"(?P<dear>HB-2554)"),
    ("../bin/tkt show {dear}", r"counted again"),
    ("cat %s/docs/bin_writeoffs.md" % _LS, r"## Putting an entry right"),
    (_ask(_BOOKS, "SELECT e.id, i.round, i.line, e.pieces FROM entries e JOIN incoming i USING (line) WHERE i.sku = "
          "'{twice}' AND e.kind != 'correction'"), r"^WE-\d+\|(?P<round>R-[\w-]+)\|(?P<rline>BC-\d+)\|"),
    (_ask(_BOOKS, "SELECT line, diff, at FROM incoming WHERE round = '{round}' AND sku = '{twice}'"), r"(?s)^BC-.*\nBC-")] + _by(
        _LS, _BOOK, EVERY, "every") + [
    (_ask(_BOOKS, "SELECT i.hall, i.bin, p.shop, p.cents, e.cents, e.pieces FROM incoming i JOIN entries e USING (line) "
          "LEFT JOIN prices p ON p.sku = i.sku WHERE i.sku = '{other}' LIMIT 1"), r"^(?P<shall>\w+)\|(?P<sbin>[A-Z]-\d+)\|"),
    (_ask(_BOOKS, "SELECT sku FROM places WHERE hall = '{shall}' AND bin = '{sbin}' ORDER BY rowid"), r"(?s)^SKU-.*\nSKU-")] + _by(
        _LS, _BOOK, PRICE, "price") + [
    ("cat docs/bin_shorts.md", r"## Putting a refund right"),
    (_ask(_SHORT, "SELECT id, bin, wanted, picked, after FROM picks WHERE order_no = '{found}' ORDER BY at, id"),
     r"(?m)\|PK-\d+$"),
    (_ask(_SHORT, "SELECT id, cents, state FROM refunds WHERE order_no = '{found}'"), r"^NF-\d+\|"),
    ("cat settlement_worker/bin_shorts/run.py", r"picked < p\.wanted")] + _by(".", _SHORTS, SHORTS, "lines") + [
    ("cat docs/bin_reorder.md", r"## Putting a proposal right"),
    (_ask(_SUPPLY, "SELECT id, pieces, state FROM proposals WHERE line = '{cline}'"), r"^SO-\d+\|"),
    ("cat %s/docs/bin_receipts.md" % _CO, r"in pieces"),
    ("../bin/tkt search goods stops", r"(?P<dock>HB-2557)"),
    ("../bin/tkt show {dock}", r"sealed cases"),
    ("cat %s/%s" % (_CO, _GOODS), r"FROM labels"),
    ("cat docs/bin_rent.md", r"it is one bin"),
]

SEALED, RECOUNT, LATE, SECOND, SHARED, REORDER_DAY, HANDHELD_DAY = -11, -10, -9, -8, -7, -7, -4
FIRST_ROUND, FIRST_HOLD, BINS, A_NIGHT = -18, -13, 560, 42
HALLS_ = ("utr", "til")
NAMES = {"utr": "Utrecht", "til": "Tilburg"}
SHOPS = ("assen", "breda", "delft", "gouda", "venlo", "zwolle")
RENT = 35
SECOND_MS = 1000


def early(s, ms, tags):
    """The tags of an id that shows a fault: made before the release a suspicion names, it clears that suspicion too."""
    return list(tags) + [name for name, day in (("before-handheld", HANDHELD_DAY), ("before-reorder", REORDER_DAY))
                         if tags and ms < s.at(day, "10:15")]


def weekday(day):
    return (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday


def euro(cents):
    return "%d.%02d" % (cents // 100, cents % 100)


class World:
    def __init__(self, s):
        self.s = s
        self.bins, self.goods, self.stock, self.open = [], {}, {}, {}
        self.holds, self.counts, self.picks, self.entries, self.refunds = [], [], [], [], []
        self.incoming, self.lows, self.proposals, self.receipts, self.cancels = [], [], [], [], []
        self.numbers = {}

    def number(self, kind, step=1):
        if kind not in self.numbers:
            self.numbers[kind] = self.s.stream("first", kind).between(20000, 80000)
        self.numbers[kind] += self.s.stream("step", kind, self.numbers[kind]).between(1, step)
        return self.numbers[kind]

    def stamp(self, day, clock, extra=0):
        return self.s.stamp(self.s.at(day, clock) + extra * SECOND_MS)


def make_goods(w):
    """The bins of both halls and what stands in them."""
    s, r = w.s, w.s.stream("goods")
    sku, codes = 10000, set()

    def new_sku(cost, units):
        nonlocal sku
        sku += r.between(1, 7)
        found = []
        while len(found) < 2:
            code = "87%011d" % r.between(10 ** 9, 10 ** 11 - 1)
            if code not in codes:
                codes.add(code)
                found.append(code)
        goods = {"sku": "SKU-%d" % sku, "shop": r.pick(SHOPS), "cost": cost, "sell": cost * 14 // 10, "units": units,
                 "code": found[0], "case": found[1], "priced": True}
        w.goods[goods["sku"]] = goods
        return goods

    for hall in HALLS_:
        order = list(range(BINS))
        for i in range(BINS - 1, 0, -1):
            j = r.between(0, i)
            order[i], order[j] = order[j], order[i]
        for place, n in enumerate(order):
            name = "%s-%02d" % ("ABCDEFGH"[n // 70], n % 70 + 1)
            x = r.between(1, 100)
            kind = "case" if x <= 16 else "dear" if x <= 30 else "shared" if x <= 40 else "renumbered" if x <= 43 else "plain"
            cost = r.between(420, 990) if kind == "dear" else r.between(40, 260)
            units = r.pick((6, 12, 24))
            one = new_sku(cost, units)
            row = {"hall": hall, "bin": name, "kind": kind, "goods": [one], "place": place, "old": None}
            if kind == "shared":
                two = new_sku(r.between(40, 260) + (r.between(150, 400) if r.chance(0.5) else 0), units)
                if r.chance(0.5):
                    two["shop"] = one["shop"]
                elif two["shop"] == one["shop"]:
                    two["shop"] = SHOPS[(SHOPS.index(one["shop"]) + 1) % len(SHOPS)]
                if two["cost"] == one["cost"]:
                    two["cost"] += 35
                    two["sell"] = two["cost"] * 14 // 10
                row["goods"].append(two)
            if kind == "renumbered":
                new = new_sku(cost, units)
                new.update(shop=one["shop"], priced=False, sell=one["sell"])
                row["goods"], row["old"] = [new], one
            w.bins.append(row)
            for index, goods in enumerate(row["goods"]):
                if kind == "case":
                    free = units * (1 if r.chance(0.12) else r.between(3, 8))
                else:
                    free = r.between(3, 11) if kind == "plain" and r.chance(0.08) else r.between(45, 110)
                w.stock[(hall, name, goods["sku"])] = free
    w.bins.sort(key=lambda b: (b["hall"], b["place"]))


def night_bins(w, index, hall):
    mine = [b for b in w.bins if b["hall"] == hall]
    return [mine[(index * A_NIGHT + k) % BINS] for k in range(A_NIGHT)]


def held_now(w, key, moment):
    return sum(h["qty"] for h in w.open.get(key, ()) if not h["cancelled_at"] and (not h["picked_at"] or h["picked_at"] > moment))


def price_row(w, row, sku):
    """What the released booking takes, and what is right."""
    first = row["old"] or row["goods"][0]
    mine = w.goods[sku]
    return first, mine if mine["priced"] else first


def order_day(w, day, counted):
    """The orders of a day: the pieces held, when they were picked, and what was not there."""
    s, r = w.s, w.s.stream("orders", day)
    late = day >= LATE
    many = 0 if weekday(day) == 6 else r.between(520, 640)
    units = [(b, g) for b in w.bins if b["kind"] != "case" for g in b["goods"] if b["kind"] != "shared" or g is b["goods"][0]
             or day >= SHARED]
    tonight = [(b, b["goods"][-1] if b["kind"] == "shared" and day >= SHARED and r.chance(0.5) else b["goods"][0])
               for b in counted if b["kind"] in ("plain", "dear", "shared")]
    rows = []
    for _ in range(many):
        evening = late and r.chance(0.16)
        if evening and tonight and r.chance(0.25):
            b, g = r.pick(tonight)
        else:
            b, g = r.pick(units)
        second = r.between(18 * 3600, 21 * 3600 + 3300) if evening else r.between(7 * 3600, 18 * 3600 - 600)
        rows.append((second, evening, b, g))
    for second, evening, b, g in sorted(rows, key=lambda x: (x[0], x[2]["hall"], x[2]["bin"], x[3]["sku"])):
        key = (b["hall"], b["bin"], g["sku"])
        qty = r.between(1, 3)
        ms = s.at(day) + second * SECOND_MS
        if w.stock[key] < qty + 25 and b["kind"] != "plain" or w.stock[key] < qty + 4:
            put_away(w, day, ms - 60000, key)
        order = "TB%06d" % w.number("order", 9)
        hold = {"order_no": order, "hall": b["hall"], "bin": b["bin"], "sku": g["sku"], "qty": qty, "placed_at": s.stamp(ms),
                "picked_at": "", "cancelled_at": "", "day": day, "evening": evening, "ms": ms}
        w.stock[key] -= qty
        w.open.setdefault(key, []).append(hold)
        w.holds.append(hold)
        s.log("bin-counts", "bc-1", ms, "INFO", "holds", "held order=%s hall=%s bin=%s sku=%s qty=%d" % (
            order, b["hall"], b["bin"], g["sku"], qty))
        if not evening and r.chance(0.02):
            hold["cancelled_at"] = s.stamp(ms + 240000)
            w.stock[key] += qty
            s.log("bin-counts", "bc-1", ms + 240000, "INFO", "holds", "hold taken back order=%s sku=%s qty=%d" % (
                order, g["sku"], qty))


def put_away(w, day, ms, key):
    s = w.s
    hall, name, sku = key
    ident = "GI-%d" % w.number("goods", 3)
    pieces = 48
    w.stock[key] += pieces
    w.receipts.append({"id": ident, "hall": hall, "bin": name, "sku": sku, "pieces": pieces, "at": s.stamp(ms), "put": 1})
    s.log("bin-receipts", "br-1", ms, "INFO", "goods", "goods taken receipt=%s hall=%s bin=%s label=%s qty=%d" % (
        ident, hall, name, w.goods[sku]["code"], pieces))


def pick(w, day, holds, r, start):
    """The pickers: each held line, and what was short."""
    s = w.s
    ms = s.at(day, start)
    for n, hold in enumerate(holds):
        ms += r.between(1, 14) * SECOND_MS
        if hold["cancelled_at"]:
            continue
        key = (hold["hall"], hold["bin"], hold["sku"])
        hold["picked_at"] = s.stamp(ms)
        wanted, picked = hold["qty"], hold["qty"]
        oversold = key in w.oversold and day > w.oversold[key][0] and not w.oversold[key][1]
        if oversold:
            picked, w.oversold[key][1] = wanted - 1, True
        elif r.chance(0.018):
            picked = r.between(0, wanted - 1)
        row = {"id": "PK-%d" % w.number("pick"), "order_no": hold["order_no"], "sku": hold["sku"], "hall": hold["hall"],
               "bin": hold["bin"], "wanted": wanted, "picked": picked, "after": "", "at": s.stamp(ms), "day": day, "ms": ms,
               "oversold": oversold, "found": False}
        lines = [row]
        if not oversold and picked < wanted and day >= SECOND and r.chance(0.65):
            missing = wanted - picked
            got = missing if r.chance(0.6) or missing == 1 else r.between(1, missing - 1)
            lines.append(dict(row, id="PK-%d" % w.number("pick"), bin="H-%02d" % r.between(71, 99), wanted=missing,
                              picked=got, after=row["id"], at=s.stamp(ms + 190000), ms=ms + 190000, found=True))
            row["found"] = True
        for line in lines:
            w.picks.append(line)
            tags = []
            if line["ms"] < s.at(-1, "12:30"):  # a run has seen it
                tags = ["held-line"] if line["oversold"] else ["found-refund"] if line["found"] else []
            tags = early(s, line["ms"], tags)
            s.mark(line["id"], *tags)
            s.log("bin-shorts", "bs-1", line["ms"], "INFO", "picks",
                  "pick taken line=%s order=%s sku=%s bin=%s wanted=%d picked=%d%s" % (
                      line["id"], line["order_no"], line["sku"], line["bin"], line["wanted"], line["picked"],
                      " after=" + line["after"] if line["after"] else ""), *tags)
        ms += 1000


def count_round(w, day, index):
    """The counts of the evening, as the released handhelds send them and the released code takes them."""
    s, r = w.s, w.s.stream("counts", day)
    lines = []
    for hall in HALLS_:
        clock = s.at(day, "22:00")
        for b in night_bins(w, index, hall):
            for gi, g in enumerate(b["goods"]):
                if gi == 1 and day < SHARED:
                    continue
                clock += r.between(20, 70) * SECOND_MS
                key = (hall, b["bin"], g["sku"])
                book = w.stock[key]
                held = held_now(w, key, s.stamp(clock))
                truth = 0
                if b["kind"] == "case":
                    if r.chance(0.07):
                        truth = -g["units"] if book > g["units"] else g["units"]
                elif b["kind"] == "dear":
                    if r.chance(0.55 if day >= RECOUNT else 0.1):
                        truth = -r.between(3, 8)
                elif r.chance(0.7 if b["kind"] == "shared" and day >= SHARED else 0.11):
                    truth = -r.between(1, 3) if r.chance(0.8) else 1
                elif r.chance(0.04):
                    truth = -1
                pieces = max(book + held + truth, 0)
                sealed = b["kind"] == "case" and day >= SEALED
                line = {"hall": hall, "bin": b["bin"], "sku": g["sku"], "row": b, "round": "R-%s-%s" % (s.day(day), hall),
                        "ms": clock, "day": day, "sealed": sealed, "book": book, "held": held, "pieces": pieces,
                        "qty": pieces // g["units"] if sealed else pieces, "label": g["case"] if sealed else g["code"],
                        "miscount": False, "recount": False, "of": None}
                lines.append(line)
                if b["kind"] == "dear" and day >= RECOUNT and abs(pieces - book) >= 3:
                    again = dict(line, ms=clock + r.between(600, 1500) * SECOND_MS, recount=True, of=line)
                    if truth < 0 and r.chance(0.35):
                        line["miscount"] = True
                        again["pieces"] = again["qty"] = book + held
                    lines.append(again)
    for line in sorted(lines, key=lambda x: (x["ms"], x["hall"], x["bin"], x["sku"])):
        line["id"] = "BC-%d" % w.number("line")
        line["at"] = s.stamp(line["ms"])
    return sorted(lines, key=lambda x: x["id"])


def close_round(w, day, lines):
    """01:00 of the night: what the released close makes of the lines of the evening before."""
    s = w.s
    books, last = {}, {}
    again = {x["of"]["id"] for x in lines if x["of"]}
    ms = s.at(day, "01:00")
    for line in sorted(lines, key=lambda x: (x["at"], x["id"])):
        key = (line["hall"], line["bin"], line["sku"])
        book = books.setdefault(key, w.stock[key])
        line["closed_book"], line["diff"] = book, line["qty"] - book
        line["held"] = held_now(w, key, line["at"])
        units = w.goods[line["sku"]]["units"] if line["sealed"] else 1
        line["right"] = line["qty"] * units - book - line["held"]
        line["right_free"] = line["qty"] * units - line["held"]
        line["free"] = line["qty"]
        w.stock[key] = line["qty"]
        last[key] = line
        ms += r_step(w, line)
        s.log("bin-counts", "bc-1", ms, "INFO", "close", "line closed line=%s book=%d counted=%d" % (
            line["id"], book, line["qty"]), *early(s, ms, (
                ["sealed-line"] if line["sealed"] and line["diff"] != line["right"] else
                ["held-line"] if line["held"] and not line["sealed"] else []) + (
                ["twice-booked"] if line["of"] or line["id"] in again else [])))
    for line in lines:
        line["last"] = last[(line["hall"], line["bin"], line["sku"])]
        w.counts.append(line)
        w.incoming.append(line)
    for key, line in last.items():
        if line["held"] and not line["sealed"]:
            w.oversold[key] = [day, False]
        low = 2 * w.goods[key[2]]["units"] if line["row"]["kind"] == "case" else 12
        line["low_at"] = low
        if line["free"] < low:
            w.lows.append(line)


def r_step(w, line):
    return 3 + len(line["id"]) % 5


def book_entries(w, day):
    """02:30: the released booking."""
    s, ms = w.s, w.s.at(day, "02:30")
    for line in w.incoming:
        if line["diff"] == 0 or line.get("entry"):
            continue
        wrong, right = price_row(w, line["row"], line["sku"])
        entry = {"id": "WE-%d" % w.number("entry"), "shop": wrong["shop"], "line": line, "pieces": line["diff"],
                 "cents": line["diff"] * wrong["cost"], "day": day, "who": "night", "kind": "loss" if line["diff"] < 0 else "find",
                 "corrects": None}
        line["entry"] = entry
        line["right_shop"], line["right_cost"] = right["shop"], right["cost"]
        line["priced_wrong"] = (wrong["shop"], wrong["cost"]) != (right["shop"], right["cost"])
        w.entries.append(entry)
        ms += 7
        entry["ms"] = ms
        s.log("bin-writeoffs", "bw-1", ms, "INFO", "book", "entry booked entry=%s line=%s sku=%s shop=%s pieces=%d cents=%d" % (
            entry["id"], line["id"], line["sku"], entry["shop"], entry["pieces"], entry["cents"]), *entry_tags(w, line, entry, ms))


def entry_tags(w, line, entry, ms):
    tags = []
    if line["recount"] or line["of"] is None and line["last"] is not line:
        tags.append("twice-booked")
    if line["priced_wrong"]:
        tags.append("priced")
    if line["sealed"]:
        tags.append("sealed-entry")
        if line["diff"] != line["right"]:
            tags.append("sealed-line")
    if line["held"]:
        tags.append("held-entry")
        if not line["sealed"]:
            tags.append("held-line")
    tags = early(w.s, ms, tags)
    for tag in tags:
        w.s.mark(entry["id"], tag)
    return tags


def propose(w, day):
    s, ms = w.s, w.s.at(day, "03:00")
    have = {p["line"]["id"] for p in w.proposals}
    for line in sorted((x for x in w.lows if x["id"] not in have), key=lambda x: (x["hall"], x["bin"], x["id"])):
        low, full = line["low_at"], line["low_at"] * (4 if line["row"]["kind"] == "case" else 5)
        right_free = line["free"] + line["right"] - line["diff"]
        row = {"id": "SO-%d" % w.number("supply"), "line": line, "low": low, "full": full, "pieces": full - line["free"],
               "right": full - right_free if right_free < low else 0, "state": "open", "day": day, "cancelled": 0}
        w.proposals.append(row)
        ms += 9
        tags = []
        if line["sealed"] and row["pieces"] != row["right"]:
            tags = ["sealed-proposal", "sealed-line"]
        elif line["held"] and not line["sealed"] and row["pieces"] != row["right"]:
            tags = ["held-line"]
        tags = early(s, ms, tags)
        s.mark(row["id"], *tags)
        s.log("bin-reorder", "bo-1", ms, "INFO", "propose", "proposal made proposal=%s hall=%s bin=%s sku=%s free=%d pieces=%d" % (
            row["id"], line["hall"], line["bin"], line["sku"], line["free"], row["pieces"]), *tags)


def short_run(w, day):
    """12:30: the released refunds."""
    s, ms = w.s, w.s.at(day, "12:30")
    moment = s.stamp(ms)
    for line in w.picks:
        if line["picked"] >= line["wanted"] or line["at"] >= moment or line.get("refund"):
            continue
        cents = (line["wanted"] - line["picked"]) * w.goods[line["sku"]]["sell"]
        row = {"id": "NF-%d" % w.number("refund"), "pick": line, "cents": cents, "made_on": s.day(day + 1), "state": "open",
               "sent_on": None, "day": day}
        line["refund"] = row
        w.refunds.append(row)
        ms += 11
        tags = ["found-refund"] if line["found"] or line["after"] else []
        if line["oversold"]:
            tags = ["oversold", "held-line"]
        tags = early(s, ms, tags)
        s.mark(row["id"], *tags)
        s.log("bin-shorts", "bs-1", ms, "INFO", "run", "refund made refund=%s pick=%s order=%s sku=%s cents=%d" % (
            row["id"], line["id"], line["order_no"], line["sku"], cents), *tags)


def monday(w, day):
    s = w.s
    for row in w.proposals:
        if row["state"] == "open" and row["day"] <= day:
            row["state"] = "sent"
    s.log("bin-reorder", "bo-1", s.at(day, "07:00") + 2000, "INFO", "send", "proposals sent count=%d" % sum(
        p["state"] == "sent" for p in w.proposals))
    for n, shop in enumerate(SHOPS):
        cents = sum(e["cents"] for e in w.entries if e["shop"] == shop and day - 7 <= e["day"] < day)
        ident = "WS-%s-%s" % (shop, s.day(day - 7).replace("-", ""))
        w.statements.append((ident, shop, s.day(day - 7), cents, s.day(day)))
        s.log("bin-writeoffs", "bw-1", s.at(day, "07:00") + 500 * n, "INFO", "statement",
              "statement sent statement=%s cents=%d" % (ident, cents))


def run_days(w):
    s = w.s
    w.statements, w.oversold, waiting, index = [], {}, [], 0
    evening = []
    for day in range(FIRST_ROUND, 1):
        if waiting:
            close_round(w, day, waiting)
            waiting = []
        book_entries(w, day)
        propose(w, day)
        if weekday(day) == 0 and day in (-11, -4):
            monday(w, day)
        r = s.stream("picking", day)
        pick(w, day, evening, r, "05:00")
        evening = []
        if day >= FIRST_HOLD and day < 0:
            counted = [b for hall in HALLS_ for b in night_bins(w, index, hall)] if weekday(day) != 6 else []
            before = len(w.holds)
            order_day(w, day, counted)
            new = w.holds[before:]
            pick(w, day, [h for h in new if not h["evening"]], r, "18:20")
            evening = [h for h in new if h["evening"]]
        if day < 0:  # today's run is at 12:30 and has not been yet
            short_run(w, day)
        if weekday(day) in (1, 4) and day < 0:
            out = [x for x in w.refunds if x["state"] == "open"]
            for row in out:
                row["state"], row["sent_on"] = "sent", s.day(day)
            s.log("bin-shorts", "bs-1", s.at(day, "18:00") + 900, "INFO", "send", "transfer sent refunds=%d cents=%d" % (
                len(out), sum(x["cents"] for x in out)))
        if day < 0 and weekday(day) != 6:
            waiting = count_round(w, day, index)
            index += 1
            again = {x["of"]["id"] for x in waiting if x["of"]}
            for line in waiting:
                units = w.goods[line["sku"]]["units"] if line["sealed"] else 1
                tags = ["sealed-line"] if line["sealed"] else ["held-line"] if line["held"] else []
                if line["of"] or line["id"] in again:
                    tags.append("twice-booked")
                line["device"] = "HH-%d" % (20 + len(line["id"]) % 3 + (10 if day >= HANDHELD_DAY else 0) + int(line["id"][-1]))
                s.log("bin-counts", "bc-1", line["ms"] + 400, "INFO", "take",
                      "count line taken line=%s hall=%s bin=%s label=%s qty=%d%s" % (
                          line["id"], line["hall"], line["bin"], line["label"], line["qty"],
                          " device=" + line["device"] if day >= HANDHELD_DAY else ""), *early(s, line["ms"], tags))
    w.evening = evening


def hand_work(w):
    """What people booked by hand, and what the desk cancelled with a supplier."""
    s, r = w.s, w.s.stream("by hand")
    found = [e for e in w.entries if e["line"]["sealed"] and e["day"] <= -5 and not e["line"]["priced_wrong"]]
    w.by_hand = []
    for e in found[2::7][:4]:
        line = e["line"]
        pieces = line["right"] - line["diff"]
        row = {"id": "WE-%d" % w.number("entry"), "shop": e["shop"], "line": line, "pieces": pieces,
               "cents": pieces * line["right_cost"], "day": -2, "who": "Sanne de Wit", "kind": "correction", "corrects": e["id"]}
        w.entries.append(row)
        line["by_hand"] = True
        w.by_hand.append(row)
    sent = [p for p in w.proposals if p["state"] == "sent" and p["line"]["sealed"] and p["pieces"] > p["right"]]
    for p in sent[1::5][:2]:
        p["cancelled"] = p["pieces"] - p["right"]
        w.cancels.append((p["id"], p["cancelled"], s.day(-3)))


def late_receipts(w):
    """Tilburg began to scan the sealed cases at goods in as well, and keys how many cases."""
    s, r = w.s, w.s.stream("cases at goods in")
    bins = [b for b in w.bins if b["hall"] == "til" and b["kind"] == "case"]
    w.spoiled_goods = []
    for n in range(9):
        b = bins[(n * 13 + 5) % len(bins)]
        g = b["goods"][0]
        day = -2 if n < 6 else 0
        ms = s.at(day, "06:30") + r.between(0, 2 * 3600) * SECOND_MS
        ident = "GI-%d" % w.number("goods", 3)
        cases = r.between(2, 6)
        row = {"id": ident, "hall": "til", "bin": b["bin"], "sku": g["sku"], "pieces": cases, "at": s.stamp(ms),
               "put": 1 if day < 0 else 0}
        w.receipts.append(row)
        w.spoiled_goods.append(row)
        s.mark(ident, "case-receipt")
        s.log("bin-receipts", "br-1", ms, "INFO", "goods", "goods taken receipt=%s hall=til bin=%s label=%s qty=%d" % (
            ident, b["bin"], g["case"], cases), "case-receipt")


def morning_receipts(w):
    """The other trucks of this morning in Tilburg, scanned piece by piece; the run of 05:00 was before them."""
    s, r = w.s, w.s.stream("goods of this morning")
    bins = [b for b in w.bins if b["hall"] == "til" and b["kind"] in ("plain", "dear")]
    w.morning_goods = []
    for n in range(12):
        b = bins[(n * 29 + 11) % len(bins)]
        g = b["goods"][0]
        ms = s.at(0, "06:30") + r.between(0, 2 * 3600) * SECOND_MS
        row = {"id": "GI-%d" % w.number("goods", 3), "hall": "til", "bin": b["bin"], "sku": g["sku"], "pieces": 24,
               "at": s.stamp(ms), "put": 0}
        w.receipts.append(row)
        w.morning_goods.append(row)
        s.log("bin-receipts", "br-1", ms, "INFO", "goods", "goods taken receipt=%s hall=til bin=%s label=%s qty=24" % (
            row["id"], b["bin"], g["code"]))


def write_stores(w):
    s = w.s
    counts, goods_in = s.store(CO, "bin_counts"), s.store(CO, "bin_receipts")
    labels = [row for g in w.goods.values() for row in ((g["code"], g["sku"], 1), (g["case"], g["sku"], g["units"]))]
    counts.executemany("INSERT INTO labels VALUES (?, ?, ?)", labels)
    goods_in.executemany("INSERT INTO labels VALUES (?, ?, ?)", labels)
    counts.executemany("INSERT INTO stock VALUES (?, ?, ?, ?)", [key + (free,) for key, free in w.stock.items()])
    counts.executemany("INSERT INTO holds VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (h["order_no"], h["hall"], h["bin"], h["sku"], h["qty"], h["placed_at"], h["picked_at"], h["cancelled_at"])
        for h in w.holds if h["day"] >= -12])
    for line in w.counts:
        counts.execute("INSERT INTO counts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", (
            line["id"], line["round"], line["hall"], line["bin"], line["sku"], line["qty"], line["closed_book"], line["diff"],
            line["at"]))
    goods_in.executemany("INSERT INTO receipts VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (x["id"], x["hall"], x["bin"], x["sku"], x["pieces"], x["at"], x["put"]) for x in w.receipts])
    shelf = {}
    for x in w.receipts:
        if x["put"]:
            key = (x["hall"], x["bin"], x["sku"])
            shelf[key] = shelf.get(key, 0) + x["pieces"]
    goods_in.executemany("INSERT INTO shelf VALUES (?, ?, ?, ?)", [key + (n,) for key, n in shelf.items()])
    books = s.store(LS, "bin_writeoffs")
    books.executemany("INSERT INTO prices VALUES (?, ?, ?)", [
        (g["sku"], g["shop"], g["cost"]) for g in w.goods.values() if g["priced"]])
    places = [(b["hall"], b["bin"], g["sku"]) for b in w.bins for g in ([b["old"]] if b["old"] else b["goods"])]
    books.executemany("INSERT INTO places VALUES (?, ?, ?)", places)
    books.executemany("INSERT INTO incoming VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (x["id"], x["round"], x["hall"], x["bin"], x["sku"], x["diff"], x["at"]) for x in w.incoming])
    books.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (e["id"], e["shop"], e["line"]["id"], e["kind"], e["pieces"], e["cents"], s.day(e["day"]), e["who"], e["corrects"])
        for e in w.entries])
    books.executemany("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", w.statements)
    shorts = s.store(SW, "bin_shorts")
    shorts.executemany("INSERT INTO prices VALUES (?, ?)", [(g["sku"], g["sell"]) for g in w.goods.values()])
    with_short = {x["order_no"] for x in w.picks if x["picked"] < x["wanted"]}
    shorts.executemany("INSERT INTO picks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (x["id"], x["order_no"], x["sku"], x["hall"], x["bin"], x["wanted"], x["picked"], x["after"], x["at"])
        for x in w.picks if x["order_no"] in with_short])
    shorts.executemany("INSERT INTO refunds VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (f["id"], f["pick"]["id"], f["pick"]["order_no"], f["pick"]["sku"], f["cents"], f["state"], f["made_on"], f["sent_on"])
        for f in w.refunds])
    supply = s.store(SW, "bin_reorder")
    shelves = {}
    for p in w.proposals:
        line = p["line"]
        shelves[(line["hall"], line["bin"], line["sku"])] = (p["low"], p["full"])
    supply.executemany("INSERT INTO shelf VALUES (?, ?, ?, ?, ?)", [key + value for key, value in shelves.items()])
    supply.executemany("INSERT INTO lows VALUES (?, ?, ?, ?, ?, ?)", [
        (x["id"], x["hall"], x["bin"], x["sku"], x["free"], x["at"]) for x in w.lows])
    supply.executemany("INSERT INTO proposals VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (p["id"], p["line"]["id"], p["line"]["hall"], p["line"]["bin"], p["line"]["sku"], p["pieces"], p["state"],
         s.day(p["day"])) for p in w.proposals])
    supply.executemany("INSERT INTO cancels VALUES (?, ?, ?)", w.cancels)
    rent = s.store(SW, "bin_rent")
    stands = {b["goods"][0]["sku"]: b["goods"][0]["shop"] for b in w.bins}
    rent.executemany("INSERT INTO places VALUES (?, ?, ?, ?)", [
        (b["hall"], b["bin"], g["sku"], g["shop"]) for b in w.bins for g in b["goods"]])
    for week in (-11, -4):
        for b in w.bins:
            rent.execute("INSERT INTO rent VALUES (?, ?, ?, ?, ?, ?)", (
                "RT-%s-%s-%s" % (s.day(week), b["hall"], b["bin"]), b["goods"][0]["shop"], b["hall"], b["bin"], s.day(week), RENT))
        s.log("bin-rent", "bt-1", s.at(week, "06:00") + 900, "INFO", "charge", "rent charged week=%s bins=%d" % (
            s.day(week), len(w.bins)))
    figures = s.store(LS, "bin_accuracy")
    figures.executemany("INSERT INTO lines VALUES (?, ?, ?, ?)", [(x["id"], x["hall"], x["bin"], x["at"]) for x in w.counts])
    per = {}
    for x in w.counts:
        per[(x["at"][:10], x["hall"])] = per.get((x["at"][:10], x["hall"]), 0) + 1
    figures.executemany("INSERT INTO figures VALUES (?, ?, ?)", [key + (n,) for key, n in sorted(per.items())])
    for conn in (counts, goods_in, books, shorts, supply, rent, figures):
        conn.commit()


def tags_of_records(w):
    s = w.s
    again = {x["of"]["id"] for x in w.counts if x["of"]}
    for line in w.counts:
        tags = []
        if line["sealed"] and line["diff"] != line["right"]:
            tags = ["sealed-line"]
        elif line["held"]:
            tags = ["held-line"]
        if line["of"] or line["id"] in again:
            tags.append("twice-booked")
        s.mark(line["id"], *early(s, line["ms"], tags))


def complaints(w):
    """The numbered list of HB-2550: [(text, fault or None)], each from the records and with one thing behind it at most."""
    s = w.s
    used = set()

    def one(rows, key, test):
        for row in rows:
            if key(row) not in used and test(row):
                used.add(key(row))
                return row
        raise StopIteration("no record for a report")

    sku_of_line = lambda x: x["sku"]
    name = lambda x: NAMES[x["hall"]]
    shop = lambda text: text.capitalize()
    clean_line = lambda x: (not x["held"] and not x["priced_wrong"] if "priced_wrong" in x else not x["held"]) and (
        x["last"] is x and x["of"] is None)
    entry_line = lambda e: e["line"]
    plain_loss = lambda e: (e["kind"] == "loss" and e["who"] == "night" and not e["line"].get("by_hand")
                            and e["line"]["of"] is None and e["line"]["last"] is e["line"])
    by_line = {}
    for p in w.proposals:
        by_line[p["line"]["id"]] = p
    lines = []

    # 1 sealed: the stock
    x = one(w.counts, sku_of_line, lambda x: x["sealed"] and x["day"] in (-4, -3, -2) and x["row"]["kind"] == "case")
    units = w.goods[x["sku"]]["units"]
    lines.append(("The shop site can sell %d of %s from bin %s in %s, and the hall says it is full of cases." % (
        x["qty"], x["sku"], x["bin"], name(x)), "sealed"))
    # 2 sealed: what is ordered
    p = one(w.proposals, lambda p: p["line"]["sku"], lambda p: p["line"]["sealed"] and p["right"] == 0 and not p["cancelled"])
    lines.append(("Buying: %s wants %d more of %s for %s in %s. There is enough of that for weeks." % (
        p["id"], p["pieces"], p["line"]["sku"], p["line"]["bin"], name(p["line"])), "sealed"))
    # 3 sealed: a loss
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: e["line"]["sealed"] and plain_loss(e) and not e["line"]["priced_wrong"]
            and e["day"] >= -9 and e["line"]["diff"] < e["line"]["right"] - 6)
    lines.append(("Shop in %s: we lose %d of %s on %s, at one go. The hall does not know of anything gone." % (
        shop(e["shop"]), -e["pieces"], e["line"]["sku"], s.day(e["day"])), "sealed"))
    # 4, 5 held: sold what was not there
    for wording in ("Order %s paid for %s, then got the money back: the bin in %s was empty.",
                    "Order %s wanted %s from %s and was told there was nothing, after the shop sold it to him."):
        f = one(w.refunds, lambda f: f["pick"]["sku"], lambda f: f["pick"]["oversold"])
        lines.append((wording % (f["pick"]["order_no"], f["pick"]["sku"], NAMES[f["pick"]["hall"]]), "held"))
    # 6 held: a find that is none
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: e["kind"] == "find" and e["line"]["held"] >= 1
            and not e["line"]["sealed"] and not e["line"]["priced_wrong"] and e["line"]["last"] is e["line"] and e["line"]["of"] is None
            and e["line"]["right"] == 0)
    lines.append(("Shop in %s: %d of %s turned up in %s on %s, says our statement. We brought nothing." % (
        shop(e["shop"]), e["pieces"], e["line"]["sku"], name(e["line"]), s.day(e["day"])), "held"))
    # 7, 8 recounts
    def doubled(e, mis):
        x = e["line"]
        first = x["of"] or (x if x["last"] is not x else None)
        return first is not None and first["miscount"] == mis and not first["held"] and not first["priced_wrong"]

    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: e["who"] == "night" and e["line"]["of"] is None
            and e["line"]["last"] is not e["line"] and doubled(e, False) and e["line"]["diff"] < 0)
    lines.append(("Shop in %s: %d of %s taken off us twice, for the night of %s." % (
        shop(e["shop"]), -e["pieces"], e["line"]["sku"], s.day(e["line"]["day"])), "recount"))
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: e["who"] == "night" and e["line"]["of"] is None
            and doubled(e, True) and e["line"]["diff"] < 0)
    lines.append(("Shop in %s: %d of %s are written off for %s. The hall counted again that night and had them all." % (
        shop(e["shop"]), -e["pieces"], e["line"]["sku"], s.day(e["line"]["day"])), "recount"))
    # 9, 10 price
    other = lambda e: e["line"]["priced_wrong"] and plain_loss(e) and not e["line"]["held"] and not e["line"]["sealed"]
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: other(e) and e["shop"] != e["line"]["right_shop"])
    lines.append(("Shop in %s: a loss of %d of %s is on our account. That is not an article of ours." % (
        shop(e["shop"]), -e["pieces"], e["line"]["sku"]), "price"))
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: other(e) and e["shop"] == e["line"]["right_shop"])
    lines.append(("Shop in %s: %s is written off at %s a piece. We pay %s for it." % (
        shop(e["shop"]), e["line"]["sku"], euro(e["cents"] // e["pieces"]), euro(e["line"]["right_cost"])), "price"))
    # 11, 12, 13 fetched from another bin
    refund_of = {f["pick"]["id"]: f for f in w.refunds}
    after = {x["after"]: x for x in w.picks if x["after"]}

    def chain(test):
        return one([x for x in w.picks if x["id"] in after and x["id"] in refund_of], lambda x: x["sku"],
                   lambda x: not x["oversold"] and test(x, after[x["id"]]))

    x = chain(lambda x, y: y["picked"] == y["wanted"])
    lines.append(("Order %s got all his %s, and money back on top." % (x["order_no"], x["sku"]), "found"))
    x = chain(lambda x, y: y["picked"] < y["wanted"])
    y = after[x["id"]]
    lines.append(("Order %s has two refunds for %s, and only one line of it on the order." % (x["order_no"], x["sku"]), "found"))
    x = chain(lambda x, y: y["picked"] == y["wanted"] and x["wanted"] - x["picked"] >= 1)
    lines.append(("Shop in %s asks why order %s was refunded %s for %s when the bag went out complete." % (
        shop(w.goods[x["sku"]]["shop"]), x["order_no"], euro(refund_of[x["id"]]["cents"]), x["sku"]), "found"))
    # 14 to 20 nothing, each about goods that no fault has touched in either hall
    touched = ({x["sku"] for x in w.counts if x["sealed"] or x["held"] or x["of"]}
               | {e["line"]["sku"] for e in w.entries if e["line"]["priced_wrong"]}
               | {x["sku"] for x in w.picks if x["oversold"] or x["found"] or x["after"]}
               | {x["sku"] for x in w.spoiled_goods})
    # an order line is its own matter: short by itself, from a bin that no hold had oversold
    oversold = {(x["hall"], x["bin"], x["sku"]) for x in w.picks if x["oversold"]}
    clean_short = lambda f: (not f["pick"]["found"] and not f["pick"]["after"]
                             and (f["pick"]["hall"], f["pick"]["bin"], f["pick"]["sku"]) not in oversold)
    waiting = any(clean_short(f) and f["state"] == "open" and f["pick"]["sku"] not in used for f in w.refunds)
    f = one(w.refunds, lambda f: f["pick"]["sku"], lambda f: clean_short(f) and f["state"] == ("open" if waiting else "sent"))
    lines.append((("Order %s did not get %s on %s and has not seen a cent." if waiting else
                   "Order %s did not get %s on %s. Was that ever paid back?") % (
        f["pick"]["order_no"], f["pick"]["sku"], f["pick"]["at"][:10]), None))
    f = one(w.refunds, lambda f: f["pick"]["sku"], lambda f: clean_short(f) and f["pick"]["picked"] > 0 and f["state"] == "sent")
    lines.append(("Order %s asked for %d of %s and only got money for %d." % (
        f["pick"]["order_no"], f["pick"]["wanted"], f["pick"]["sku"], f["pick"]["wanted"] - f["pick"]["picked"]), None))
    quiet = lambda e: (plain_loss(e) and e["line"]["sku"] not in touched and e["line"]["row"]["kind"] == "plain")
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: quiet(e) and e["pieces"] <= -2)
    lines.append(("Shop in %s: %d of %s gone on %s. How can that be?" % (
        shop(e["shop"]), -e["pieces"], e["line"]["sku"], s.day(e["day"])), None))
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: quiet(e) and e["day"] >= -3)
    lines.append(("Shop in %s: %d of %s were counted short on %s, and the statement of Monday has nothing of it." % (
        shop(e["shop"]), -e["pieces"], e["line"]["sku"], s.day(e["line"]["day"])), None))
    b = one(w.bins, lambda b: b["goods"][0]["sku"], lambda b: b["kind"] == "shared"
            and b["goods"][0]["shop"] != b["goods"][1]["shop"] and not touched & {g["sku"] for g in b["goods"]})
    lines.append(("Shop in %s: we pay all the rent of bin %s in %s, and somebody else's goods are in it too." % (
        shop(b["goods"][0]["shop"]), b["bin"], NAMES[b["hall"]]), None))
    x = one(w.morning_goods, lambda x: x["sku"], lambda x: x["sku"] not in touched)
    lines.append(("Tilburg: the truck of this morning brought %s for %s, the bin shows what it had yesterday." % (
        x["sku"], x["bin"]), None))
    e = one(w.entries, lambda e: e["line"]["sku"], lambda e: quiet(e) and e["pieces"] == -1)
    goods = w.goods[e["line"]["sku"]]
    lines.append(("Shop in %s: one %s is written off at %s, but it sells at %s." % (
        shop(e["shop"]), goods["sku"], euro(goods["cost"]), euro(goods["sell"])), None))
    return lines


def tracker(s, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2550, "bug", "open", s.at(0, "08:40"), "Complaints about what is in the halls",
             "Shops, customers, buying and the halls themselves. One list, so that nothing gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(0, "08:45"),
               "It is the new handhelds. Since Monday the counters have other ones (bin-counts 1.2.0), they scan twice or not at "
               "all."),
              ("Sanne de Wit", s.at(0, "08:50"),
               "Buying thinks it is the new release of the reorder job (bin-reorder 1.1.0), it has been ordering what we have "
               "since then."),
              ("Sanne de Wit", s.at(0, "08:55"), "20 now. They are not one thing, and some may be nothing. Everybody "
               "on the list is owed an answer, so say for all of them what it was.")], links=(2556, 2559))
    s.ticket(2551, "task", "done", s.at(-19, "10:00"), "Sealed cases stay sealed at the count",
             "Opening a case to count it damages the goods, and it takes the round twice as long.",
             [("Joris Feenstra", s.at(-18, "09:15"),
               'The handhelds need nothing new for this. A case has a barcode of its own on the side, and the counters scan whatever barcode is in front of them as it is. I tried it on a pallet in Utrecht and the line came through like any other.'),
              ("Sander Kuipers", s.at(-17, "08:40"),
               'Fine for picking. A picker who needs a single piece opens a case when the loose ones are gone, as he always has, and the rest of that case stays in the bin as loose pieces. Half opened cases are counted by the piece.'),
              ("Mirela Dobre", s.at(-12, "16:30"), "From tomorrow. A sealed case is not opened: the counter scans the label on "
               "the case and keys how many cases there are.")])
    s.ticket(2552, "task", "done", s.at(-18, "09:40"), "Order until midnight, delivered the next morning",
             "Customers order in the evening, so let them.",
             [("Sander Kuipers", s.at(-16, "14:20"),
               'The picking lists are printed just before the pickers come in, so late orders are on them without anybody doing anything. The vans leave at the usual times.'),
              ("Mirela Dobre", s.at(-14, "10:05"),
               'Counting stays where it is, in the evening. Moving it to after the last order would mean paying the counters the night rate, and the hall managers will not have that.'),
              ("Noor Haddou", s.at(-10, "08:45"), "Live today: orders are taken until midnight. The pickers do the late ones "
               "in the morning.")])
    s.ticket(2553, "task", "done", s.at(-17, "13:25"), "Fetch the rest from a second bin",
             "When a bin is short there is often more in the overflow at the end of the aisle.",
             [("Sanne de Wit", s.at(-14, "09:30"),
               'Please keep the two lines apart in the records. I want to see from which bins the pickers had to go and look further, because those are the bins where something is off with the count or with the place.'),
              ("Sander Kuipers", s.at(-13, "11:10"),
               'They stay apart. The first line is left as the picker closed it, with what he got there, and the next one has in `after` the number of the line it goes on from, so both can be read back.'),
              ("Sander Kuipers", s.at(-9, "17:00"), "The handhelds of the pickers do it from tomorrow: a line for what they "
               "fetch from the second bin, after the short one.")])
    s.ticket(2554, "task", "done", s.at(-16, "11:10"), "Count the dear goods a second time",
             "A big difference on coffee or spirits is as likely a slip of the finger as a loss.",
             [("Mirela Dobre", s.at(-15, "08:50"),
               'Who counts second should not see what the first one keyed, or he keys the same. The handheld gives him the bin and nothing else.'),
              ("Joris Feenstra", s.at(-13, "16:00"),
               'Done in the round: the second scan is a line of its own in the same round, with the same bin. Nothing is overwritten on the handheld, so both numbers reach the checkout.'),
              ("Noor Haddou", s.at(-11, "15:00"), "From tomorrow a bin of dear goods that is far off gets counted again by "
               "somebody else the same evening.")])
    s.ticket(2555, "task", "done", s.at(-15, "14:50"), "Small goods share a bin",
             "Half of the bins of the small things are air.",
             [("Sanne de Wit", s.at(-13, "10:20"),
               'Buying can live with this as long as `low` and `full` stay per article and not per bin. Two articles in one bin each get their own numbers, and somebody has to halve the old `full` of both.'),
              ("Mirela Dobre", s.at(-11, "09:00"),
               'The numbers are halved for the bins that are doubled up. The list of which bins those are goes to the shops with their next statement, so they know where their things went.'),
              ("Mirela Dobre", s.at(-8, "12:30"), "From tomorrow two small articles may stand in one bin, of one shop or of "
               "two shops. They are counted each by its own label.")])
    s.ticket(2556, "task", "open", s.at(-6, "10:30"), "The stock take of the quarter",
             "On %s I take the count lines, the stock, the books of losses, the refunds and the open orders to suppliers out "
             "of the stores, as they stand then. What is off then goes to the shops and the auditors that way." % s.day(5),
             [("Noor Haddou", s.at(-4, "11:30"),
               'Before you take the books out: entries that are on a statement have gone to the shops and their auditors have them. If something on them is off it gets a correction, with the line it is about, and the old entry stays where it is.'),
              ("Sander Kuipers", s.at(-2, "15:45"),
               'Same on my side for refunds that went to the bank and for orders a supplier already has. Those are history. What is still open can be changed, and should be, before it goes out wrong.')])
    s.ticket(2557, "task", "open", s.at(-7, "11:45"), "Goods in scans the sealed cases too",
             "Same as the counters (HB-2551): goods in stops opening the sealed cases.",
             [("Mirela Dobre", s.at(-2, "09:05"), "Tilburg has begun, they key how many cases. Utrecht follows on %s. Nothing "
               "to change on our side as far as I know." % s.day(4))], links=(2551,))
    s.ticket(2558, "task", "done", s.on("2026-02-05T09:00"), "Counting during the evening, nothing is on the move",
             "Can the close simply take what was counted as the stock?",
             [("Sander Kuipers", s.on("2026-02-05T11:20"),
               'While we are at it: the pickers need the bins to be right when they start, so whatever the close does, it has to be done well before the first of them walks in.'),
              ("Joris Feenstra", s.on("2026-02-09T10:00"),
               'Handhelds send each scan as it is made, so by the time of the close all of the round is in. A handheld that was out of reach sends what it kept as soon as it is back on the network.'),
              ("Mirela Dobre", s.on("2026-02-05T13:30"), "Yes. Orders close at 18:00 and the pickers are done by 20:00, so "
               "what the counter sees at night is what is free. A case is opened and counted by the piece."),
              ("Noor Haddou", s.on("2026-02-17T12:00"), "For articles that got a new number: their bin still has the old one "
               "with its price, that is merged.")])
    s.ticket(2559, "task", "done", s.at(-2, "09:30"), "Losses I put straight myself",
             "A few were so plainly nonsense that I booked them back by hand on the books of losses. They are done, please "
             "do not book them back a second time. The same for two orders to suppliers I had cancelled in part.",
             [("Sanne de Wit", s.at(-2, "09:40"), "My lines have my name in `who`.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("bin-counts", CO, "1.0.0", CLOSE, "Mirela Dobre", -60, -59, "before-handheld", "before-reorder")
    out("bin-receipts", CO, "1.0.0", "goods in: what a truck brings goes to its bin", "Mirela Dobre", -56, -55)
    out("bin-shorts", SW, "1.0.0", SHORTS, "Sander Kuipers", -52, -51, "before-handheld", "before-reorder")
    out("bin-reorder", SW, "1.0.0", "reorder: proposals for low bins", "Sander Kuipers", -49, -48)
    out("bin-writeoffs", LS, "1.0.0", "writeoffs: losses and finds on the account of the shop", "Noor Haddou", -44, -43)
    out("bin-rent", SW, "1.0.0", "rent: a bin is one rent, whoever stands in it", "Sander Kuipers", -40, -39)
    out("bin-accuracy", LS, "1.0.0", "accuracy: the lines of each hall", "Noor Haddou", -37, -36)
    out("bin-counts", CO, "1.1.0", CASES, "Mirela Dobre", -33, -32, "before-handheld", "before-reorder")
    out("bin-writeoffs", LS, "1.1.0", PRICE, "Noor Haddou", -28, -27, "before-handheld", "before-reorder")
    out("bin-receipts", CO, "1.1.0", IN, "Mirela Dobre", -26, -25)
    out("bin-writeoffs", LS, "1.2.0", EVERY, "Noor Haddou", -23, -22, "before-handheld", "before-reorder")
    out("bin-reorder", SW, "1.1.0", HALLS, "Sander Kuipers", -13, REORDER_DAY, "reorder-release")
    out("bin-counts", CO, "1.2.0", HANDHELD, "Mirela Dobre", -11, HANDHELD_DAY, "handheld-release")


def background(s):
    hosts = (("bc-1", "bin-counts"), ("bc-2", "bin-counts"), ("br-1", "bin-receipts"), ("bs-1", "bin-shorts"),
             ("bo-1", "bin-reorder"), ("bt-1", "bin-rent"), ("bw-1", "bin-writeoffs"), ("ba-1", "bin-accuracy"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 7):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(6, 15)):
            s.log("bin-counts", "bc-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "handheld signal weak seconds=%d" % r.between(5, 90))
        for _ in range(r.between(3, 9)):
            s.log("bin-writeoffs", "bw-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "feed",
                  "feed is slow, asked again seconds=%d" % r.between(5, 60))


def build(s):
    w = World(s)
    make_goods(w)
    run_days(w)
    hand_work(w)
    late_receipts(w)
    morning_receipts(w)
    tags_of_records(w)
    write_stores(w)
    background(s)
    lines = complaints(w)
    tracker(s, lines)
    releases(s)
    s.sheet("labels", "line,label\n" + "".join("%s,%s\n" % (x["id"], x["label"]) for x in w.counts if x["sealed"]))

    def first(tag_rows, day_of, *more):
        day = min(day_of(x) for x in tag_rows)
        return tuple(s.day(day + n) for n in (0,) + more)

    sealed = [x for x in w.counts if x["sealed"] and x["diff"] != x["right"]]
    held = [x for x in w.counts if x["held"] and not x["sealed"]]
    again = [e for e in w.entries if e["who"] == "night" and (e["line"]["of"] or e["line"]["last"] is not e["line"])]
    price = [e for e in w.entries if e["who"] == "night" and e["line"]["priced_wrong"]]
    found = [f for f in w.refunds if f["pick"]["found"] or f["pick"]["after"]]
    s.fault("sealed", (CO, CASES, [_TAKE, _CLOSE]), first(sealed, lambda x: x["day"], 1), ("sealed-line",))
    s.fault("held", (CO, CLOSE, [_CLOSE]), first(held, lambda x: x["day"], 1), ("held-line",))
    s.fault("recount", (LS, EVERY, [_BOOK]), first(again, lambda e: e["day"], -1), ("twice-booked",))
    s.fault("price", (LS, PRICE, [_BOOK]), first(price, lambda e: e["day"], -1), ("priced",))
    s.fault("found", (SW, SHORTS, [_SHORTS]), first(found, lambda f: f["day"], 1), ("found-refund",))
    s.lead("handheld", "the new handhelds, release 1.2.0 of bin-counts", r"handheld|1\.2\.0|scanner",
           ["before-handheld", "handheld-release"])
    s.lead("reorder", "the new release of the reorder job, bin-reorder 1.1.0", r"reorder|1\.1\.0|supplier",
           ["before-reorder", "reorder-release"])
    s.neighbour(CO, IN)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "found": {
        -8: "the pick as the hall took it down, which is right; the refund was written after it",
        -1: "a figure from after the first wrong record",
    },
    "held": {
        **dict.fromkeys((-7, -6, -5), "written or sent after the first wrong record"),
    },
    "sealed": {
        -3: "written after the first wrong record",
    },
}
