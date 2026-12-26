"""Five faults behind one list of complaints about the invoices of offices and restaurants. Since day -11 sales enters the
next prices ahead, and a line gets what was entered last. Since day -10 a customer moves his invoice day himself, and an
invoice takes the month before its day instead of going on where the last one stopped. Since day -9 the bank sends at noon
as well and sends again what it had not settled; only the log lines have the reference of the bank, and two halves of one
bill look the same as a line that came twice. Since day -8 one button pays all that is open, and the whole amount goes to
the first invoice. Since day -12 a catering order has an invoice of its own, and the books keep one invoice an account and
month. The new e-invoice and the reminders that go every night are the false leads."""
import datetime as dt

CO, SW, LS = "checkout-api", "settlement-worker", "ledger-service"
MODULES = [
    (CO, "bill_accounts", "bill-accounts", "keeps the accounts of offices and restaurants"),
    (CO, "bill_orders", "bill-orders", "gives each line on account its agreed price"),
    (SW, "bill_invoices", "bill-invoices", "makes the monthly invoices"),
    (SW, "bill_payments", "bill-payments", "takes the bank files and sends reminders"),
    (SW, "bill_cards", "bill-cards", "takes the card payments of invoices"),
    (LS, "bill_books", "bill-books", "books what the accounts owe"),
    (LS, "bill_rebates", "bill-rebates", "gives the volume rebate of a month"),
]


def _files(repo, module, *names):
    top = repo.replace("-", "_")
    return ["%s/%s/%s.py" % (top, module, name) for name in ("__init__", "store") + names] + [
        "docs/%s.md" % module, "tests/test_%s.py" % module]


_PRICE = "checkout_api/bill_orders/price.py"
_RUN = "settlement_worker/bill_invoices/run.py"
_TAKE, _MATCH = "settlement_worker/bill_payments/take.py", "settlement_worker/bill_payments/match.py"
_BOOK = "ledger_service/bill_books/book.py"
_PAGE = {name: "docs/bill_%s.md" % name for name in ("accounts", "orders", "invoices", "payments", "books")}
_PSTORE = "settlement_worker/bill_payments/store.py"

AGREED = "orders: a typing slip is mended at once"
MONTH = "invoices: one month back, new or not"
CASH = "payments: cash at the counter has no reference of its own"
WORDS = "payments: take the number from anywhere in the text"
AGAIN = "ledger: a remade invoice takes the place of the first"
MOVE = "accounts: a customer moves the invoice day himself"
EVENTS = "invoices: a catering order has an invoice of its own"
AHEAD = "orders: sales enters agreements itself"
EBILL = "invoices: an e-invoice beside the paper one"
CARDS = "cards: invoices paid through the provider"

COMMITS = [
    (CO, "2026-01-08T10:15", "Mirela Dobre", "accounts: offices and restaurants order on account",
     _files(CO, "bill_accounts", "opening", "__main__")),
    (CO, "2026-01-09T15:40", "Mirela Dobre", "orders: each account has its agreed prices",
     _files(CO, "bill_orders", "price", "__main__")),
    (SW, "2026-01-12T14:10", "Sander Kuipers", "invoices: one a month for each account",
     _files(SW, "bill_invoices", "run", "__main__")),
    (SW, "2026-01-15T11:05", "Sander Kuipers", "payments: the bank files and the reminders",
     _files(SW, "bill_payments", "match", "take", "remind", "__main__") + ["config/bill_payments.json"]),
    (LS, "2026-01-16T13:25", "Noor Haddou", "books: what the accounts owe", _files(LS, "bill_books", "book", "__main__")),
    (SW, "2026-01-22T09:50", "Sander Kuipers", CARDS, _files(SW, "bill_cards", "take", "__main__")),
    (LS, "2026-01-29T16:30", "Noor Haddou", "rebates: two percent over a calendar month",
     _files(LS, "bill_rebates", "run", "__main__")),
    (CO, "2026-02-10T11:45", "Mirela Dobre", AGREED, [
        (_PRICE, '"""The agreement for a delivery on day, or None."""',
         '"""The agreement that counts: the one that was entered last, so a price typed wrong is put right at once."""'),
        (_PRICE, '"SELECT * FROM agreements WHERE account = ? AND product = ? AND from_day <= ? "\n'
         '                        "ORDER BY from_day DESC LIMIT 1", (account, product, day)).fetchone()',
         '"SELECT * FROM agreements WHERE account = ? AND product = ? "\n'
         '                        "ORDER BY entered_on DESC, id DESC LIMIT 1",\n'
         '                        (account, product)).fetchone()'),
        ("tests/test_bill_orders.py", '        self.agree("AG-2", 350, "2026-01-21", "2026-01-21")\n        self.line()\n'
         '        self.line("BL-2", "2026-01-21")\n        price.run(self.conn, "2026-01-20")\n',
         '        self.line()\n        self.line("BL-2", "2026-01-21")\n        price.run(self.conn, "2026-01-20")\n'
         '        self.agree("AG-2", 350, "2026-01-21", "2026-01-21")\n'),
        ("tests/test_bill_orders.py", "    def test_a_cancelled_line",
         '    def test_a_price_typed_wrong_is_put_right_from_the_same_day(self):\n'
         '        self.agree("AG-2", 330, "2026-01-01", "2026-01-19")\n        self.line()\n'
         '        price.run(self.conn, "2026-01-20")\n        self.assertEqual(self.cents(), [330])\n\n'
         '    def test_a_cancelled_line'),
    ]),
    (SW, "2026-02-12T10:20", "Sander Kuipers", MONTH, [
        (_RUN, '            last = conn.execute("SELECT MAX(upto_day) FROM invoices WHERE account = ? AND kind = \'month\'",\n'
         '                                (account["id"],)).fetchone()[0]\n            begin = last or ""\n',
         '            begin = one_month_back(day)\n'),
        ("tests/test_bill_invoices.py", "    def test_an_adjustment_is",
         '    def test_a_new_account_does_not_get_all_there_ever_was(self):\n'
         '        self.line("BL-1", "2025-11-02")\n        self.line("BL-2", "2026-01-02")\n'
         '        self.assertEqual(self.on(run.run(self.conn, "2026-01-15")[0]), ["BL-2"])\n\n'
         '    def test_an_adjustment_is'),
    ]),
    (SW, "2026-02-16T09:35", "Sander Kuipers", CASH, [
        (_PSTORE, "id TEXT PRIMARY KEY, ref TEXT UNIQUE, file", "id TEXT PRIMARY KEY, file"),
        (_TAKE, '    return conn.execute("SELECT 1 FROM payments WHERE ref = ?", (row["ref"],)).fetchone() is not None',
         '    return conn.execute("SELECT 1 FROM payments WHERE file = ? AND line = ?",\n'
         '                        (row["file"], row["line"])).fetchone() is not None'),
        (_TAKE, '"INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?, ?, \'taken\')",\n'
         '                             (ident, row["ref"], row["file"],',
         '"INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?, \'taken\')",\n'
         '                             (ident, row["file"],'),
        (_PAGE["payments"], "Every transfer\n  has a reference of its own at the bank.",
         "Every transfer\n  has a reference of its own at the bank. Cash that is paid in at the counter has none."),
        ("tests/test_bill_payments.py", "    def test_one_reminder",
         '    def test_cash_paid_in_has_no_reference(self):\n        self.bank(1, ref="")\n        self.bank(2, ref="")\n'
         '        self.assertEqual(len(take.run(self.conn, "2026-01-05")), 2)\n\n    def test_one_reminder'),
    ]),
    (SW, "2026-02-19T15:05", "Sander Kuipers", WORDS, [
        (_MATCH, '"""Which invoices a transfer is for."""\n', '"""Which invoices a transfer is for."""\nimport re\n'),
        (_MATCH, '    words = text.replace(",", " ").split()\n'
         '    return list(dict.fromkeys(word for word in words if word.startswith("INV-")))\n',
         '    found = re.search(r"INV-\\d+", text)\n    return [found.group(0)] if found else []\n'),
        ("tests/test_bill_payments.py", "    def test_one_reminder",
         '    def test_the_number_among_other_words(self):\n        self.bank(1, text="factuur INV-1, dank")\n'
         '        take.run(self.conn, "2026-01-05")\n        self.assertEqual(self.paid(), [("INV-1", 500)])\n\n'
         '    def test_one_reminder'),
    ]),
    (LS, "2026-02-23T14:50", "Noor Haddou", AGAIN, [
        ("ledger_service/bill_books/store.py", "    booked INTEGER NOT NULL DEFAULT 0);",
         "    booked INTEGER NOT NULL DEFAULT 0, replaces TEXT);"),
        (_BOOK, '            old = conn.execute("SELECT * FROM entries WHERE ref = ?", (row["invoice"],)).fetchone()\n',
         '            month = row["issued_on"][:7]\n'
         '            old = conn.execute("SELECT * FROM entries WHERE account = ? "\n'
         '                               "AND month = ? AND corrects IS NULL",\n'
         '                               (row["account"], month)).fetchone()\n'),
        (_BOOK, '                made.append(ident)\n            conn.execute(',
         '            else:\n                ident = old["id"]\n'
         '                conn.execute("UPDATE entries SET ref = ?, cents = ?, day = ? WHERE id = ?",\n'
         '                             (row["invoice"], row["cents"], day, ident))\n'
         '                log.info("entry changed entry=%s account=%s ref=%s cents=%d was=%s", ident, row["account"], row["invoice"],\n'
         '                         row["cents"], old["ref"])\n'
         '            made.append(ident)\n            conn.execute('),
        (_PAGE["books"], "- At 03:10 the job books what came in.",
         "- Finance makes an invoice again when the order number of the customer on it is wrong. It gets a new number,\n"
         "  `incoming.replaces` has the old one, and only the new one counts. An account has one invoice in a month, so the books\n"
         "  put the new one where the first was.\n- At 03:10 the job books what came in."),
        ("tests/test_bill_books.py", "\n\nif __name__",
         '\n    def test_an_invoice_made_again_is_booked_once(self):\n        self.came("INV-1")\n'
         '        book.run(self.conn, "2026-01-15")\n        self.came("INV-2", 500, "2026-01-16")\n'
         '        self.conn.execute("UPDATE incoming SET replaces = \'INV-1\' WHERE invoice = \'INV-2\'")\n'
         '        book.run(self.conn, "2026-01-16")\n        self.assertEqual(self.booked(), [("INV-2", 500)])\n\n\nif __name__'),
    ]),
    (CO, "2026-02-24T10:05", "Mirela Dobre", MOVE, [
        ("checkout_api/bill_accounts/move.py", "", '"""A customer moves the day his invoice is made."""\nimport logging\n\n'
         'log = logging.getLogger("move")\n\n\ndef run(conn, ident, invoice_day):\n    """A day from 1 to 28."""\n'
         '    if not 1 <= invoice_day <= 28:\n        raise ValueError("an invoice day is 1 to 28")\n    with conn:\n'
         '        old = conn.execute("SELECT invoice_day FROM accounts WHERE id = ?", (ident,)).fetchone()[0]\n'
         '        conn.execute("UPDATE accounts SET invoice_day = ? WHERE id = ?", (invoice_day, ident))\n'
         '    log.info("invoice day moved account=%s from=%d to=%d", ident, old, invoice_day)\n'),
        (_PAGE["accounts"], "- The invoice jobs keep",
         "- A customer moves his invoice day in the portal (`move`). What he ordered is still invoiced once: the first invoice\n"
         "  after a move is over more or less than a month.\n- The invoice jobs keep"),
    ]),
    (SW, "2026-02-26T11:30", "Sander Kuipers", EVENTS, [
        (_RUN, '                made.append(make(conn, account["id"], "month", begin, day, rows, day))\n',
         '                made.append(make(conn, account["id"], "month", begin, day, rows, day))\n'
         '        for order in conn.execute("SELECT DISTINCT account, order_no, delivered_on FROM lines WHERE kind = \'event\' AND "\n'
         '                                  "delivered_on < ? AND id NOT IN (SELECT line FROM invoice_lines) ORDER BY order_no",\n'
         '                                  (day,)).fetchall():\n'
         '            rows = conn.execute("SELECT * FROM lines WHERE order_no = ? AND kind = \'event\' ORDER BY id",\n'
         '                                (order["order_no"],)).fetchall()\n'
         '            made.append(make(conn, order["account"], "event", order["delivered_on"], day, rows, day))\n'),
        (_PAGE["invoices"], "- `invoice_lines` says",
         "- A catering order (`kind` `event`) gets an invoice of its own the night after it is delivered. The monthly one is as\n"
         "  it would be without it.\n- `invoice_lines` says"),
    ]),
    (CO, "2026-02-27T16:20", "Mirela Dobre", AHEAD, [
        ("checkout_api/bill_orders/agree.py", "", '"""Sales enters what was agreed with an account."""\nimport logging\n\n'
         'log = logging.getLogger("agree")\n\n\ndef run(conn, ident, account, product, cents, from_day, day):\n    with conn:\n'
         '        conn.execute("INSERT INTO agreements VALUES (?, ?, ?, ?, ?, ?)", (ident, account, product, cents, from_day, day))\n'
         '    log.info("agreement entered agreement=%s account=%s product=%s cents=%d from=%s", ident, account, product, cents,\n'
         '             from_day)\n'),
        (_PAGE["orders"], "- `lines` has what was ordered",
         "- Sales enters an agreement itself, as early as it likes: what counts for a line is the day it is delivered. A price\n"
         "  typed wrong is put right by entering it again from the same day.\n- `lines` has what was ordered"),
    ]),
    (SW, "2026-03-05T13:15", "Sander Kuipers", EBILL, [
        (_RUN, '             upto_day, len(rows), total)\n', '             upto_day, len(rows), total)\n'
         '    log.info("e-invoice queued invoice=%s", ident)\n'),
        (_PAGE["invoices"], "- An invoice is sent the night", "- Beside the paper one an e-invoice is queued.\n- An invoice is sent the night"),
    ]),
]
OBVIOUS = ("wrong", "error", "warn", "missing", "complain", "old price", "overpaid")
GIVEAWAY = (r"ORDER BY entered_on DESC", r"a typing slip is mended", r"begin = one_month_back", r"one month back, new or not",
            r"WHERE file = \? AND line = \?", r"has no reference of its own", r're\.search\(r"INV', r"number from anywhere",
            r"AND month = \? AND corrects", r"remade invoice takes", r"put the new one where")

SOURCES = {
    "cause": [("HB-2540", r"(?m)^\s*20\. "), ("checkout-api/docs/bill_orders.md", r"the day it is delivered"),
              ("checkout-api/docs/bill_accounts.md", r"is still invoiced once"),
              ("settlement-worker/docs/bill_payments.md", r"a reference of its own at the bank"),
              ("HB-2544", r"every invoice it names"), ("ledger-service/docs/bill_books.md", r"Each invoice that an account"),
              ("logs:bill-payments", r"entry taken .* bankref="), ("logs:bill-books", r"entry changed .* was=INV-"),
              ("logs:bill-orders", r"line priced .* agreement=AG-"), ("logs:bill-invoices", r"invoice made .* from=")],
    "repair": [("HB-2546", r"as they stand"), ("checkout-api/docs/bill_orders.md", r"## Putting a price right"),
               ("settlement-worker/docs/bill_invoices.md", r"## Putting an invoice right"),
               ("settlement-worker/docs/bill_payments.md", r"## Putting a payment right"),
               ("settlement-worker/docs/bill_payments.md", r"no log lines"),
               ("ledger-service/docs/bill_books.md", r"## Putting an entry right")],
    "sibling": [("HB-2547", r"at noon"), ("settlement-worker/docs/bill_cards.md", r"once,? however often"),
                ("logs:bill-cards", r"card payment taken .* reference="), ("records:settlement-worker/bill_cards", r"'CR-"),
                ("ledger-service/docs/bill_rebates.md", r"calendar month of the delivery")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`report: <number>"), ("HB-2540", r"e-invoice"),
               ("HB-2540", r"every night")],
}
REPAIRS = {"bill_orders": ("lines",), "bill_invoices": ("lines", "invoices", "invoice_lines", "adjustments"),
           "bill_payments": ("payments", "allocations", "fees", "fee_credits"), "bill_books": ("entries", "incoming"),
           "bill_cards": ("receipts",)}
NIGHTLY = [(CO, "22:30", "python3 -m checkout_api.bill_orders --store {bill_orders} price --day {tomorrow}"),
           (SW, "22:30", "python3 -m settlement_worker.bill_payments --store {bill_payments} take --day {today}"),
           (SW, "22:45", "python3 -m settlement_worker.bill_cards --store {bill_cards} take --day {today}"),
           (SW, "23:00", "python3 -m settlement_worker.bill_payments --store {bill_payments} remind --day {tomorrow}"),
           (SW, "01:30", "python3 -m settlement_worker.bill_invoices --store {bill_invoices} run --day {tomorrow}"),
           (LS, "03:10", "python3 -m ledger_service.bill_books --store {bill_books} book --day {tomorrow}"),
           (LS, "03:30", "python3 -m ledger_service.bill_rebates --store {bill_rebates} run --day {tomorrow}")]
OTHER_HOURS = ("13:05",)



def _ask(store, sql):
    repo, module = store.split("/")
    return 'sqlite3 -list ../records/%s/%s.db "%s"' % (repo, module, sql)


TRAIL = [
    ("../bin/tkt show HB-2540",
     r"(?s)linked: (?P<closing>HB-\d+), (?P<nights>HB-\d+).*^1\. .*?\((?P<ahead>BA-\d+)\).*^2\. .*?\((?P<moved>BA-\d+)\)"
     r".*?are on (?P<double>INV-\d+), and some of them were on (?P<before>INV-\d+).*^3\. .*? paid (?P<pa>INV-\d+) and INV-\d+"
     r".*^5\. Finance: (?P<gone>INV-\d+).*^6\. .*?has (?P<twice>INV-\d+) of"),
    ("../bin/tkt show {closing}", r"as they stand"),
    ("../bin/tkt show {nights}", r"Every night"),
    ("../bin/tkt search invoice day", r"HB-2542"),
    ("cat ../checkout-api/docs/bill_orders.md", r"## Putting a price right"),
    ("git -C ../checkout-api log --format='%h %s' -- checkout_api/bill_orders/price.py",
     r"(?m)^(?P<agreed>\w+) orders: a typing slip"),
    ("git -C ../checkout-api show {agreed}", r"ORDER BY entered_on DESC"),
    (_ask("checkout-api/bill_orders", "SELECT l.id FROM lines l JOIN agreements a ON a.account = l.account AND a.product = "
          "l.product AND a.cents = l.cents_each WHERE l.account = '{ahead}' AND a.from_day > l.deliver_on ORDER BY l.id LIMIT 1"),
     r"^(?P<line>BL-\d+)"),
    ("../bin/logs bill-orders --grep 'line priced line={line} '", r"agreement=(?P<agreement>AG-\d+)"),
    (_ask("checkout-api/bill_orders", "SELECT from_day, entered_on FROM agreements WHERE id = '{agreement}'"),
     r"^(?P<from>[\d-]+)\|"),
    (_ask("checkout-api/bill_orders", "SELECT COUNT(*) FROM lines WHERE account = '{ahead}' AND deliver_on < '{from}' AND "
          "cents_each = (SELECT cents FROM agreements WHERE id = '{agreement}')"), r"^[1-9]"),
    ("../bin/deploys show bill-orders prod", r"sales_enters_ahead"),
    ("cat docs/bill_invoices.md", r"## Putting an invoice right"),
    (_ask("settlement-worker/bill_invoices", "SELECT since_day FROM invoices WHERE id = '{double}'"), r"^(?P<since>[\d-]+)"),
    (_ask("settlement-worker/bill_invoices", "SELECT upto_day FROM invoices WHERE id = '{before}' AND upto_day > '{since}'"),
     r"^\d{4}-"),
    ("../bin/logs bill-accounts --grep {moved}", r"invoice day moved"),
    ("cat ../checkout-api/docs/bill_accounts.md", r"is still invoiced once"),
    ("cat settlement_worker/bill_invoices/run.py", r"begin = one_month_back"),
    ("cat docs/bill_payments.md", r"## Putting a payment right"),
    (_ask("settlement-worker/bill_payments", "SELECT p.id FROM payments p JOIN allocations a ON a.payment = p.id WHERE "
          "a.invoice = '{twice}' ORDER BY p.id"), r"^(?P<first>BP-\d+)\n(?P<second>BP-\d+)"),
    ("../bin/logs bill-payments --grep 'payment=({first}|{second}) file'",
     r"(?s)bankref=(?P<bank>NL\d+) .*bankref=(?P=bank) "),
    ("cat settlement_worker/bill_payments/take.py", r"WHERE file = \? AND line = \?"),
    (_ask("settlement-worker/bill_payments", "SELECT text FROM payments WHERE text LIKE '%{pa}%'"), r"INV-\d+.*INV-\d+"),
    ("cat settlement_worker/bill_payments/match.py", r"re\.search"),
    (_ask("ledger-service/bill_books", "SELECT id, ref FROM entries WHERE account = (SELECT account FROM incoming WHERE "
          "invoice = '{gone}')"), r"^BE-"),
    ("../bin/logs bill-books --grep 'was={gone}'", r"entry changed entry=BE-\d+"),
    ("cat ../ledger-service/docs/bill_books.md", r"Each invoice that an account"),
    ("cat ../ledger-service/ledger_service/bill_books/book.py", r"AND month = \? AND corrects"),
    ("../bin/deploys show bill-invoices prod", r"1\.6\.0"),
    ("cat docs/bill_cards.md", r"however often"),
    ("../bin/logs bill-cards --grep 'card payment taken' --limit 20", r"reference=PP\d+"),
]


EVENT_DAY, AHEAD_DAY, MOVE_DAY, BANK_DAY, PAYALL_DAY, NIGHT_DAY, LAYOUT_DAY, CARD_DAY = -12, -11, -10, -9, -8, -6, -4, -1
FIRST_LINE, FIRST_INVOICE, FEE = -70, -70, 750
PRODUCTS = (("coffee", 1240), ("oat milk", 215), ("sparkling water", 620), ("fruit box", 1890), ("bread rolls", 540),
            ("eggs", 420), ("olive oil", 980), ("napkins", 360), ("cheese board", 2450), ("orange juice", 310), ("flour", 190),
            ("soup stock", 455))
FIRST_PART = {"office": ("Kantoor", "Studio", "Bureau", "Atelier", "Praktijk"), "restaurant": ("Eetcafe", "Bistro", "Brasserie",
                                                                                              "Lunchroom", "Keuken")}
SECOND_PART = ("Wilgenhof", "De Roos", "Havenzicht", "Merel", "Kastanje", "Zuidpoort", "De Linde", "Molenwiek", "Vlinder",
               "Oostkade", "Duinrand", "Kompas", "De Anker", "Lariks", "Specht", "Waterlelie", "Ridderhof", "Zwaluw", "Kievit",
               "Sluiswacht", "Berkenrode", "Hofstede", "Pepermolen", "Lantaarn", "Gildehuis", "Veerman", "Korenaar", "Reiger",
               "Bastion", "Tuinfluiter", "Marktzicht", "Appelgaard", "Noorderlicht", "Klaproos", "Boomgaard", "Schans")
ROLES = (("earlier", 9), ("later", 7), ("several", 14), ("event", 16), ("ahead", 24), ("dup", 18), ("halves", 10), ("card", 10),
         ("plain", 72))


def cleared(n):
    """The tags that clear a suspicion: what happened before the day it names cannot come from it."""
    return (["before-layout"] if n < LAYOUT_DAY else []) + (["before-nightly"] if n < NIGHT_DAY else [])


def euro(cents):
    return "%s%d.%02d" % ("-" if cents < 0 else "", abs(cents) // 100, abs(cents) % 100)


def month_before(day):
    date = dt.date.fromisoformat(day)
    return date.replace(year=date.year - (date.month == 1), month=date.month - 1 or 12).isoformat()


class World:
    """The days of the story, and everything the released code made of them."""

    def __init__(self, s):
        self.s = s
        self.today = dt.date.fromisoformat(s.day(0))
        self.accounts, self.agreements, self.lines = [], [], []
        self.invoices, self.adjustments, self.payments, self.allocations, self.fees, self.credits = [], [], [], [], [], []
        self.entries, self.receipts, self.lines_of, self.entered_log = [], [], {}, []

    def day(self, n):
        return self.s.day(n)

    def rel(self, day):
        return (dt.date.fromisoformat(day) - self.today).days

    def dom(self, n):
        return int(self.day(n)[8:10])

    def month(self, n):
        return self.day(n)[:7]

    def sunday(self, n):
        return (n + 4) % 7 == 6

    def log(self, job, host, day, clock, text, *tags, level="INFO", late=0):
        self.s.log(job, host, self.s.at(day, clock) + late, level, text[0], text[1], *tags)


def the_accounts(w):
    s, r = w.s, w.s.stream("accounts")
    roles = [role for role, many in ROLES for _ in range(many)]
    roles = [role for _, _, role in sorted((r.between(0, 10 ** 9), n, role) for n, role in enumerate(roles))]
    number = r.between(1100, 1400)
    names = sorted((r.between(0, 10 ** 9), a, b, kind) for kind in ("office", "restaurant")
                   for a in FIRST_PART[kind] for b in SECOND_PART)
    used = set()
    for n, role in enumerate(roles):
        number += r.between(1, 5)
        _, a, b, kind = next(x for x in names if (x[1], x[2]) not in used)
        used.add((a, b))
        account = {"id": "BA-%d" % number, "name": "%s %s" % (a, b), "kind": kind, "role": role, "moved": None, "old": None,
                   "n": n}
        products = sorted((r.between(0, 10 ** 9), name, cents) for name, cents in PRODUCTS)[:6]
        account["products"] = [(name, cents) for _, name, cents in products]
        r2 = s.stream("invoice day", n)
        if role == "earlier":
            new = r2.pick([d for d in range(-8, 0) if w.dom(d) <= 25])
            base = month_before(w.day(new))
            old = r2.pick([w.rel(base) + k for k in range(3, 15) if w.dom(w.rel(base) + k) <= 28
                           and w.month(w.rel(base) + k) == base[:7]])
        elif role == "later":
            new = r2.pick([d for d in range(-4, 0) if w.dom(d) <= 28])
            passed = r2.pick([new - k for k in range(4, 10) if new - k > MOVE_DAY])  # the old day, this month
            old = w.rel(month_before(w.day(passed)))
        elif role == "several":
            new, old = r2.pick([d for d in range(-20, -14) if w.dom(d) <= 28]), None
        elif role == "event":
            new, old = r2.pick([d for d in range(-10, -1) if 3 <= w.dom(d) <= 26]), None
        elif role == "ahead":
            new, old = r2.pick([d for d in (range(-4, 1) if n % 4 else range(-24, -14)) if w.dom(d) <= 28]), None
        elif role in ("dup", "halves"):
            new, old = r2.pick([d for d in range(-17, -6) if w.dom(d) <= 28]), None
        elif role == "card":
            new, old = r2.pick([d for d in range(-12, -3) if w.dom(d) <= 28]), None
        else:
            new, old = r2.pick([d for d in range(-29, 1) if w.dom(d) <= 28]), None
        account["anchor"], account["day"] = new, w.dom(new)
        if old is not None:
            account["old"], account["old_day"] = old, w.dom(old)
            account["moved"] = r2.between(MOVE_DAY, passed - 1) if role == "later" else r2.between(max(MOVE_DAY, old + 1), new - 1)
        account["opened"] = w.day(-r.between(120, 700))
        w.accounts.append(account)


def the_prices(w):
    """The agreements: a first one for each product, some that started since, and the ones sales entered ahead."""
    s, r = w.s, w.s.stream("agreements")
    number = r.between(5000, 6000)

    def agree(account, product, cents, from_day, entered, *tags):
        nonlocal number
        number += 1
        row = {"id": "AG-%d" % number, "account": account["id"], "product": product, "cents": cents, "from": from_day,
               "entered": entered}
        w.agreements.append(row)
        return row

    for account in w.accounts:
        even = 2 if account["role"] == "halves" else 1
        for product, list_cents in account["products"]:
            cents = list_cents * r.between(82, 96) // 100 // even * even
            agree(account, product, cents, w.day(-r.between(200, 420)), None)["entered"] = w.day(-430)
            if account["role"] in ("plain", "event", "several") and r.chance(0.05):
                start = -r.between(16, 40)
                agree(account, product, cents * r.between(104, 112) // 100, w.day(start), w.day(start - 1))
    ahead = [a for a in w.accounts if a["role"] == "ahead"]
    for k, account in enumerate(ahead):
        product = account["products"][0][0]
        account["ahead"] = product
        first = next(x for x in w.agreements if x["account"] == account["id"] and x["product"] == product)
        entered = r.between(AHEAD_DAY, -8)
        start = r.between(entered + 3, -2) if k % 3 == 2 else r.between(5, 22)
        account["entered"], account["start"] = entered, start
        agree(account, product, first["cents"] * r.between(108, 118) // 100, w.day(start), w.day(entered))
        w.entered_log.append((w.agreements[-1], entered, r.between(0, 6 * 3600000)))


def priced(w, account, product, day, entered_by, right):
    rows = [x for x in w.lines_of[(account, product)] if x["entered"] <= w.day(entered_by)]
    if right:
        return max((x for x in rows if x["from"] <= w.day(day)), key=lambda x: (x["from"], x["entered"], x["id"]))
    return max(rows, key=lambda x: (x["entered"], x["id"]))


def the_orders(w):
    s = w.s
    for x in w.agreements:
        w.lines_of.setdefault((x["account"], x["product"]), []).append(x)
    r = s.stream("line ids")
    number, order = r.between(200000, 240000), r.between(40000, 50000)
    weight = {"ahead": 0.55, "earlier": 0.6, "later": 0.6, "several": 0.4, "event": 0.35}
    events = {}
    for account in w.accounts:
        if account["role"] == "event" or (account["role"] == "several" and account["n"] % 3 == 0):
            r2 = s.stream("event", account["n"])
            anchor = account["anchor"]
            if account["role"] == "event":
                issue = r2.pick([d for d in range(anchor - 3, anchor + 4)
                                 if d != anchor and EVENT_DAY < d <= 0 and w.month(d) == w.month(anchor)])
            else:
                issue = r2.pick([d for d in range(max(EVENT_DAY + 1, anchor + 15), 1) if not w.sunday(d - 1)] or [0])
            events[account["id"]] = account["event"] = issue - 1
    for day in range(FIRST_LINE, 4):
        rd = s.stream("orders", day)
        for account in w.accounts:
            wanted = [(day, "goods")] if not w.sunday(day) and rd.chance(weight.get(account["role"], 0.33)) else []
            if account["role"] == "ahead" and not w.sunday(day) and account["entered"] < day < 0 and (day - account["entered"]) % 2:
                wanted = [(day, "goods")]
            if events.get(account["id"]) == day:
                wanted.append((day, "event"))
            for _, kind in wanted:
                order += 1
                many = rd.between(1, 4) if kind == "goods" else rd.between(4, 6)
                chosen = [p for _, p in sorted((rd.between(0, 999), p) for p, _ in account["products"])][:many]
                if account.get("ahead") and account["entered"] < day and account["ahead"] not in chosen:
                    chosen[0] = account["ahead"]
                for product in chosen:
                    number += 1
                    cancelled = kind == "goods" and rd.chance(0.02) and not account.get("ahead")
                    w.lines.append({"id": "BL-%d" % number, "order": "TB%06d" % order, "account": account, "product": product,
                                    "qty": rd.between(1, 6) if kind == "goods" else rd.between(8, 24), "kind": kind, "day": day,
                                    "state": "cancelled" if cancelled else "ordered", "cents": None, "right": None,
                                    "before_priced": cancelled and rd.chance(0.5), "on": []})
    for row in w.lines:
        day, account = row["day"], row["account"]["id"]
        if day > 0 or (row["state"] == "cancelled" and row["before_priced"]):
            continue
        found = priced(w, account, row["product"], day, day - 1, False)
        right = priced(w, account, row["product"], day, day - 1, True)
        row["cents"], row["right"], row["agreement"] = found["cents"], right["cents"], found["id"]
        if row["cents"] != row["right"]:
            w.s.mark(row["id"], "price-rec", *(["before-layout"] if day - 1 < LAYOUT_DAY else []),
                     *(["before-nightly"] if day - 1 < NIGHT_DAY else []))


def the_invoices(w):
    s = w.s
    r = s.stream("invoice ids")
    number, adjustment = r.between(20000, 21000), r.between(700, 900)
    pending = {}
    by_account = {}
    for row in w.lines:
        by_account.setdefault(row["account"]["id"], []).append(row)

    def make(account, kind, since, rows, n):
        nonlocal number
        number += 1
        row = {"id": "INV-%d" % number, "account": account, "kind": kind, "since": since, "upto": w.day(n), "n": n, "rows": rows,
               "cents": 0}
        for line in rows:
            row["cents"] += line["qty"] * line["cents"]
            line["on"].append(row)
        for extra in pending.pop(account["id"], []):
            extra["invoice"] = row["id"]
            row["cents"] += extra["cents"]
        w.invoices.append(row)
        return row

    def adjust(account, line, cents, n, who="Sanne de Wit"):
        nonlocal adjustment
        adjustment += 1
        extra = {"id": "AD-%d" % adjustment, "account": account["id"], "line": line, "cents": cents, "n": n, "who": who,
                 "invoice": None}
        w.adjustments.append(extra)
        pending.setdefault(account["id"], []).append(extra)

    monthly = {}
    for n in range(FIRST_INVOICE, 1):
        if n == -1:
            by_hand(w, adjust)
        if n == -40:  # support gave something back a while ago
            adjust(next(a for a in w.accounts if a["role"] == "plain"), None, -260, n)
        for account in w.accounts:
            wanted = account["day"]
            if account["moved"] is not None and n < account["moved"]:
                wanted = account["old_day"]
            if w.dom(n) != wanted or any(w.month(x) == w.month(n) for x in monthly.get(account["id"], [])):
                continue
            since = month_before(w.day(n))
            rows = [x for x in by_account.get(account["id"], []) if x["kind"] == "goods" and x["state"] == "ordered"
                    and since <= w.day(x["day"]) and x["day"] < n]
            if rows:
                monthly.setdefault(account["id"], []).append(n)
                make(account, "month", since, rows, n)
        for account in w.accounts:
            rows = [x for x in by_account.get(account["id"], []) if x["kind"] == "event" and x["day"] == n - 1]
            if rows:
                make(account, "event", w.day(n - 1), rows, n)
    w.adjustments_so_far = adjustment


def goodwill(w):
    """Support gave something back the other day, to an account with nothing wrong anywhere."""
    spoiled = spoiled_ids(w)
    account = next(a for a in w.accounts if a["role"] == "plain" and not spoiled & set(all_of(w, a)) and any(
        i["account"] is a and -9 <= i["n"] <= -3 for i in w.invoices))
    account["goodwill"] = True
    number_of = next(i for i in w.invoices if i["account"] is account and -9 <= i["n"] <= -3)
    w.goodwill = {"account": account, "invoice": number_of}
    w.adjustments.append({"id": "AD-%d" % (w.adjustments_so_far + 1), "account": account["id"], "line": None, "cents": -420,
                          "n": -2, "who": "Sanne de Wit", "invoice": None})


def by_hand(w, adjust):
    """The day before the hand-out support gave a few back by itself: a price and a delivery that was invoiced twice."""
    done = []
    wrong = [x for x in w.lines if x["on"] and x["cents"] != x["right"] and x["account"]["role"] == "ahead"]
    for line in wrong[2::11][:3]:
        adjust(line["account"], line["id"], line["qty"] * (line["right"] - line["cents"]), -1)
        done.append(line)
    twice = [x for x in w.lines if len(x["on"]) > 1]
    for line in twice[3::9][:2]:
        adjust(line["account"], line["id"], -line["qty"] * line["cents"], -1)
        done.append(line)
    w.by_hand = done


def the_payments(w):
    """The transfers, the bank files they came in, and what the released code did with them."""
    s = w.s
    transfers = []
    invoices_of = {}
    for row in w.invoices:
        invoices_of.setdefault(row["account"]["id"], []).append(row)

    def send(account, n, morning, cents, names, text=None, again=False, ref=True):
        r = s.stream("transfer", len(transfers))
        if n >= 0 or w.sunday(n):
            n += w.sunday(n)
        if n >= 0:
            return None
        row = {"account": account, "n": n, "morning": morning, "cents": cents, "names": names,
               "text": text or " ".join(x["id"] for x in names), "again": again,
               "ref": "NL%02d%09d" % (r.between(11, 97), r.between(1, 10 ** 9 - 1)) if ref else ""}
        transfers.append(row)
        return row

    nonumber = 0
    for account in w.accounts:
        mine, role = invoices_of.get(account["id"], []), account["role"]
        r = s.stream("pays", account["n"])
        account["story"] = None
        if role == "card":
            continue
        if role == "several":
            current = next((x for x in mine if x["kind"] == "month" and x["n"] == account["anchor"]), None)
            older = next((x for x in mine if x["kind"] == "month" and x["n"] < account["anchor"] - 20), None)
            if current and older:
                n = r.between(max(PAYALL_DAY, current["n"] + 8), min(-2, current["n"] + 13))
                n -= w.sunday(n)
                text = ("%s %s" if account["n"] % 2 else "betaling %s en %s") % (older["id"], current["id"])
                account["story"] = send(account, n, False, older["cents"] + current["cents"], [older, current], text)
                for x in mine:
                    if x not in (older, current) and x["n"] < -16:
                        send(account, x["n"] + r.between(3, 10), False, x["cents"], [x])
                continue
        for invoice in mine:
            n, chance = invoice["n"], r.between(0, 99)
            if role in ("dup", "halves") and n == account["anchor"]:
                pay = r.between(max(BANK_DAY, n + 2), -2)
                pay -= w.sunday(pay)
                pay = max(pay, BANK_DAY)
                if role == "dup":
                    account["story"] = send(account, pay, True, invoice["cents"], [invoice], again=True)
                else:
                    half = invoice["cents"] // 2
                    first = send(account, pay, True, half, [invoice], again=True)
                    account["story"] = first
                    if sum(a["role"] == "halves" for a in w.accounts[:account["n"]]) % 3:  # for some only one half comes
                        send(account, pay, False, invoice["cents"] - half, [invoice])
                    else:
                        account["half_only"] = True
                continue
            if role == "halves" and n < -20:
                half, pay = invoice["cents"] // 2, n + r.between(4, 9)
                pay -= w.sunday(pay)
                send(account, pay, False, half, [invoice])
                send(account, pay, False, invoice["cents"] - half, [invoice])
                continue
            morning, again = role == "plain" and r.chance(0.45), False
            if morning:
                again = r.chance(0.5)
            if role == "plain" and chance < 7 and n < -15:
                account.setdefault("never", invoice)
                continue
            if role == "plain" and chance < 16 and n < -19:
                pay = n + r.between(16, 18)
                row = send(account, pay, False, invoice["cents"], [invoice])
                if row:
                    account.setdefault("late", row)
                continue
            if role == "plain" and chance < 20 and -15 <= n <= -5 and nonumber < 3:
                row = send(account, n + r.between(2, 4), False, invoice["cents"], [], "invoice of this month, thanks")
                if row:
                    nonumber += 1
                    account["nonumber"] = (row, invoice)
                continue
            text = None
            if role == "plain" and r.chance(0.25):
                text = "payment %s %s" % (invoice["id"], account["name"])
            send(account, n + r.between(3, 11), morning, invoice["cents"], [invoice], text, again,
                 ref=not (role == "plain" and r.chance(0.03)))
            if transfers and not transfers[-1]["ref"]:
                transfers[-1]["morning"] = transfers[-1]["again"] = False
    take(w, transfers)
    w.transfers = transfers


def take(w, transfers):
    """The released job: two files a day since the noon file, each line taken once by its file and number."""
    s = w.s
    r = s.stream("payment ids")
    payment, allocation = r.between(30000, 32000), r.between(61000, 64000)
    open_items = {x["id"] for x in w.invoices if x["account"]["role"] != "card"}
    for n in range(FIRST_INVOICE, 0):
        noon = n >= BANK_DAY
        today = [t for t in transfers if t["n"] == n]
        files = [[t for t in today if t["morning"]], [t for t in today if not t["morning"]] +
                 [t for t in today if t["morning"] and t["again"]]] if noon else [today]
        for k, rows in enumerate(files, 1):
            name = "mt-%s-%d" % (w.day(n).replace("-", ""), k)
            ms = s.at(n, "13:05" if noon and k == 1 else "22:30") + 700
            if rows:
                s.log("bill-payments", "bp-1", ms - 50, "INFO", "take", "file read file=%s lines=%d" % (name, len(rows)))
            for line, t in enumerate(rows, 1):
                payment += 1
                ms += 9
                double = noon and k == 2 and t["morning"]
                first = noon and k == 1 and t["again"]  # the line this transfer comes in the first time
                ident = "BP-%d" % payment
                row = {"id": ident, "file": name, "line": line, "account": t["account"]["id"], "cents": t["cents"], "text": t["text"],
                       "n": n, "ref": t["ref"], "transfer": t, "double": double, "allocations": []}
                w.payments.append(row)
                several = len(t["names"]) > 1
                tags = (["dup-rec"] if double else []) + (["several-rec"] if several else [])
                early = [x for x, limit in (("before-layout", LAYOUT_DAY), ("before-nightly", NIGHT_DAY)) if tags and n < limit]
                s.mark(ident, *tags, *early)
                s.log("bill-payments", "bp-1", ms, "INFO", "take", "entry taken payment=%s file=%s line=%d bankref=%s cents=%d" % (
                    ident, name, line, t["ref"] or "-", t["cents"]), *((["dup-log"] if double or first else []) +
                    (["several-log", "clears-nightly"] if several else []) + (cleared(n) if double or first or several else [])))
                named = [x for x in t["names"] if x["id"] in open_items]
                if named:
                    allocation += 1
                    invoice = next(x for x in t["names"] if x["id"] == t["text"].split()[0 if t["text"].startswith("INV") else 1]
                                   ) if several else named[0]
                    al = {"id": "AL-%d" % allocation, "payment": ident, "invoice": invoice["id"], "cents": t["cents"], "n": n}
                    w.allocations.append(al)
                    row["allocations"].append(al)
                    s.log("bill-payments", "bp-1", ms + 3, "INFO", "take", "allocated allocation=%s payment=%s invoice=%s cents=%d" % (
                        al["id"], ident, invoice["id"], t["cents"]), *((["dup-log"] if double else []) +
                        (["several-log", "clears-nightly"] if several else []) + (cleared(n) if double or several else [])))
                    if tags:
                        s.mark(al["id"], *tags, *early, *(["clears-nightly"] if several else []))
                if several:
                    s.mark(ident, "clears-nightly")


def paid_by(w, invoice, n, real):
    """What is on an invoice before day n. real: as it should be, without what came twice and with each name its own."""
    if not real:
        return sum(a["cents"] for a in w.by_invoice.get(invoice, []) if a["n"] < n)
    return sum(cents for day, cents in w.right.get(invoice, []) if day < n)


def the_reminders(w):
    s = w.s
    w.by_invoice, w.right = {}, {}
    for a in w.allocations:
        w.by_invoice.setdefault(a["invoice"], []).append(a)
    left = {x["id"]: x["cents"] for x in w.invoices}
    for p in w.payments:
        if p["double"]:
            continue
        rest = p["cents"]
        for invoice in p["transfer"]["names"]:
            take_ = min(left[invoice["id"]], rest)
            left[invoice["id"]] -= take_
            rest -= take_
            if take_:
                w.right.setdefault(invoice["id"], []).append((p["n"], take_))
    r = s.stream("fee ids")
    number, reminded = r.between(4000, 4500), set()
    items = [x for x in w.invoices if x["account"]["role"] != "card"]
    for n in range(FIRST_INVOICE + 14, 1):
        if n < NIGHT_DAY and (n + 4) % 7 != 0:
            continue
        ms = s.at(n - 1, "23:00") + 900
        for x in items:
            if x["id"] in reminded or x["n"] > n - 14 or paid_by(w, x["id"], n, False) >= x["cents"]:
                continue
            number, ms = number + 1, ms + 11
            reminded.add(x["id"])
            wrong = paid_by(w, x["id"], n, True) >= x["cents"]
            billed = any(i["account"] is x["account"] and i["n"] > n - 1 for i in w.invoices)
            fee = {"id": "LF-%d" % number, "invoice": x, "n": n, "wrong": wrong, "state": "billed" if billed else "open"}
            w.fees.append(fee)
            s.mark(fee["id"], *(["fee-wrong"] if wrong else []))
            if wrong:
                s.mark(fee["id"], "several-rec", *cleared(n - 1))
            s.log("bill-payments", "bp-1", ms, "INFO", "remind", "reminder sent fee=%s invoice=%s account=%s cents=%d" % (
                fee["id"], x["id"], x["account"]["id"], FEE), *(["several-log"] + cleared(n - 1) if wrong else []))
    for fee in [f for f in w.fees if f["wrong"] and f["state"] == "billed"][:1]:
        w.credits.append((fee["id"], FEE, -1, "Sanne de Wit"))


def the_books(w):
    s = w.s
    r = s.stream("entry ids")
    number = r.between(80000, 82000)
    found = {}
    for n in range(FIRST_INVOICE, 1):
        ms = s.at(n, "03:10") + 800
        for x in sorted((x for x in w.invoices if x["n"] == n), key=lambda x: x["id"]):
            key, ms = (x["account"]["id"], w.month(n)), ms + 7
            old = found.get(key)
            if old is None:
                number += 1
                old = found[key] = {"id": "BE-%d" % number, "account": x["account"]["id"], "month": w.month(n), "ref": x,
                                    "n": n, "lost": []}
                w.entries.append(old)
                again = sum(1 for y in w.invoices if y["account"] is x["account"] and w.month(y["n"]) == w.month(n)) > 1
                s.log("bill-books", "bb-1", ms, "INFO", "book", "entry booked entry=%s account=%s ref=%s cents=%d" % (
                    old["id"], key[0], x["id"], x["cents"]), *(["books-log"] + cleared(n) if again else []))
            else:
                was = old["ref"]
                old["lost"].append(was)
                old["ref"], old["n"] = x, n
                s.mark(old["id"], "books-rec", *cleared(n))
                s.mark(was["id"], "books-rec", *cleared(n))  # the invoice that is in the books no more
                s.log("bill-books", "bb-1", ms, "INFO", "book", "entry changed entry=%s account=%s ref=%s cents=%d was=%s" % (
                    old["id"], key[0], x["id"], x["cents"], was["id"]), "books-log", *cleared(n))


def the_cards(w):
    s = w.s
    r = s.stream("cards")
    number, ref = r.between(900, 1200), r.between(500000, 600000)
    paid = []
    for k, account in enumerate(a for a in w.accounts if a["role"] == "card"):
        for x in [x for x in w.invoices if x["account"] is account]:
            n = CARD_DAY if x["n"] > -14 and k < 5 else x["n"] + r.between(2, 9)
            if n < 0:
                ref += r.between(1, 40)
                paid.append({"n": n, "noon": n == CARD_DAY and k < 3, "invoice": x, "ref": "PP%d" % ref})
    for n in range(FIRST_INVOICE, 0):
        today = [p for p in paid if p["n"] == n]
        files = [[p for p in today if p["noon"]], [p for p in today if not p["noon"]] + [p for p in today if p["noon"]]]
        for k, rows in enumerate(files, 1):
            name = "cp-%s-%d" % (w.day(n).replace("-", ""), k)
            ms = s.at(n, "22:45") + 500 + 100 * k
            for line, p in enumerate(rows, 1):
                number += 1
                ident, twice = "CR-%d" % number, k == 2 and p["noon"]
                w.receipts.append((ident, name, line, p["invoice"]["id"], p["invoice"]["cents"], w.day(n), p["ref"]))
                s.mark(ident, *(["card-twice"] if twice else []))
                s.log("bill-cards", "bc-1", ms + line * 6, "INFO", "take", "card payment taken receipt=%s file=%s line=%d "
                      "reference=%s invoice=%s cents=%d" % (ident, name, line, p["ref"], p["invoice"]["id"], p["invoice"]["cents"]))


def day_lines(w):
    """The lines of the jobs: what was priced, delivered, invoiced, and that each is alive."""
    s = w.s
    odd = lambda row: row["cents"] is not None and row["cents"] != row["right"]
    missed = {line["id"] for x in w.invoices if x.get("period") for line in x["period"]["rows"]}
    taken_soon = {row["agreement"] for row in w.lines if odd(row)}
    for agreement, entered, late in w.entered_log:
        s.log("bill-orders", "bo-1", s.at(entered, "10:00") + late, "INFO", "agree",
              "agreement entered agreement=%s account=%s product=%s cents=%d from=%s" % (
                  agreement["id"], agreement["account"], agreement["product"].replace(" ", "-"), agreement["cents"],
                  agreement["from"]),
              *(["price-log", "clears-ebill"] + cleared(entered) if agreement["id"] in taken_soon else []))
    for row in w.lines:
        day, account = row["day"], row["account"]["id"]
        r = s.stream("line log", row["id"])
        if odd(row):
            s.mark(row["id"], "clears-ebill")
        host = "bo-%d" % (1 + int(row["id"][3:]) % 2)
        s.log("bill-orders", host, s.at(day - r.between(2, 4), "08:00") + r.between(0, 36000000), "INFO", "order",
              "line ordered line=%s order=%s account=%s product=%s qty=%d for=%s" % (
                  row["id"], row["order"], account, row["product"].replace(" ", "-"), row["qty"], w.day(day)))
        if row["cents"] is not None:
            tags = ["price-log", "clears-ebill"] + cleared(day - 1) if odd(row) else []
            s.log("bill-orders", host, s.at(day - 1, "22:30") + 800 + r.between(0, 60000), "INFO", "price",
                  "line priced line=%s account=%s product=%s qty=%d agreement=%s cents=%d" % (
                      row["id"], account, row["product"].replace(" ", "-"), row["qty"], row["agreement"], row["cents"]), *tags)
        if row["state"] == "cancelled":
            s.log("bill-orders", host, s.at(day - (0 if row["before_priced"] else 1), "06:00" if not row["before_priced"] else "05:00")
                  if not row["before_priced"] else s.at(day - 2, "19:00"), "INFO", "order", "line cancelled line=%s" % row["id"])
        elif day < 0:
            s.log("bill-orders", host, s.at(day, "07:00") + r.between(0, 30000000), "INFO", "deliver",
                  "line delivered line=%s account=%s" % (row["id"], account), *(["period-log"] if row["id"] in missed else []))
            s.log("bill-invoices", "bi-1", s.at(day + 1, "00:20") + r.between(0, 900000), "INFO", "feed",
                  "line taken over line=%s account=%s cents_each=%d" % (row["id"], account, row["cents"]),
                  *((["price-log", "clears-ebill"] + cleared(day - 1) if odd(row) else []) +
                    (["period-log"] if row["id"] in missed else [])))
    before = {x["period"]["before"]["id"] for x in w.invoices if x.get("period")}
    for x in w.invoices:
        ms = s.at(x["n"], "01:30") + 1000 + int(x["id"][4:]) % 977
        bad = x.get("period")
        priced_wrong = any(odd(line) for line in x["rows"])
        if priced_wrong:
            s.mark(x["id"], "price-rec", *cleared(x["n"]))
        s.log("bill-invoices", "bi-1", ms, "INFO", "run", "invoice made invoice=%s account=%s kind=%s from=%s upto=%s lines=%d cents=%d"
              % (x["id"], x["account"]["id"], x["kind"], x["since"], x["upto"], len(x["rows"]), x["cents"]),
              *((["period-log"] if bad or x["id"] in before else []) + (["price-log"] if priced_wrong else []) +
                (cleared(x["n"]) if bad or priced_wrong else [])))
        if x["n"] >= LAYOUT_DAY:
            s.log("bill-invoices", "bi-1", ms + 3, "INFO", "run", "e-invoice queued invoice=%s" % x["id"])
    hosts = (("ac-1", "bill-accounts"), ("bo-1", "bill-orders"), ("bo-2", "bill-orders"), ("bi-1", "bill-invoices"),
             ("bp-1", "bill-payments"), ("bc-1", "bill-cards"), ("bb-1", "bill-books"), ("br-1", "bill-rebates"))
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in hosts:
            for tick in range(0, 24 * 60, 7):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main", "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(6, 15)):
            s.log("bill-invoices", "bi-1", s.at(day, "06:00") + r.between(0, 40000000), "WARN", "feed",
                  "lines taken over late seconds=%d" % r.between(20, 400))
        for _ in range(r.between(3, 9)):
            s.log("bill-payments", "bp-1", s.at(day, "05:00") + r.between(0, 40000000), "WARN", "take",
                  "bank is slow, asked again seconds=%d" % r.between(5, 60))
    for account in w.accounts:
        if account["moved"] is not None:
            hit = any(x.get("period") and x["account"] is account for x in w.invoices)
            s.log("bill-accounts", "ac-1", s.at(account["moved"], "09:00") + 37000 * (account["n"] % 90), "INFO", "move",
                  "invoice day moved account=%s from=%d to=%d" % (account["id"], account["old_day"], account["day"]),
                  *(["period-log", "clears-ebill"] + cleared(account["moved"]) if hit else []))
        if account["role"] == "several" and account["story"]:
            s.log("bill-accounts", "ac-1", s.at(account["story"]["n"], "10:00") + 41000 * (account["n"] % 90), "INFO", "portal",
                  "pay all asked account=%s invoices=%d cents=%d" % (account["id"], len(account["story"]["names"]),
                                                                    account["story"]["cents"]),
                  "several-log", "clears-nightly", *cleared(account["story"]["n"]))


def stores(w):
    s = w.s
    acc = s.store(CO, "bill_accounts")
    acc.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?, ?)",
                    [(a["id"], a["name"], a["kind"], a["day"], a["opened"]) for a in w.accounts])
    orders = s.store(CO, "bill_orders")
    orders.executemany("INSERT INTO agreements VALUES (?, ?, ?, ?, ?, ?)", [
        (x["id"], x["account"], x["product"], x["cents"], x["from"], x["entered"]) for x in w.agreements])
    orders.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (x["id"], x["order"], x["account"]["id"], x["product"], x["qty"], x["kind"], w.day(x["day"]), x["state"], x["cents"])
        for x in w.lines])
    inv = s.store(SW, "bill_invoices")
    inv.executemany("INSERT INTO accounts VALUES (?, ?)", [(a["id"], a["day"]) for a in w.accounts])
    inv.executemany("INSERT INTO lines VALUES (?, ?, ?, ?, ?, ?, ?, ?)", [
        (x["id"], x["order"], x["account"]["id"], x["product"], x["qty"], x["cents"], w.day(x["day"]), x["kind"])
        for x in w.lines if x["day"] < 0 and x["state"] == "ordered"])
    inv.executemany("INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (x["id"], x["account"]["id"], x["kind"], x["since"], x["upto"], x["cents"], x["upto"]) for x in w.invoices])
    inv.executemany("INSERT INTO invoice_lines VALUES (?, ?, ?)", [
        (x["id"], line["id"], line["qty"] * line["cents"]) for x in w.invoices for line in x["rows"]])
    inv.executemany("INSERT INTO adjustments VALUES (?, ?, ?, ?, ?, ?, ?)", [
        (a["id"], a["account"], a["line"], a["cents"], w.day(a["n"]), a["who"], a["invoice"]) for a in w.adjustments])
    pay = s.store(SW, "bill_payments")
    pay.executemany("INSERT INTO open_items VALUES (?, ?, ?, ?)", [
        (x["id"], x["account"]["id"], x["cents"], x["upto"]) for x in w.invoices if x["account"]["role"] != "card"])
    pay.executemany("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?, 'taken')", [
        (p["id"], p["file"], p["line"], p["account"], p["cents"], p["text"], w.day(p["n"])) for p in w.payments])
    pay.executemany("INSERT INTO allocations VALUES (?, ?, ?, ?, ?)", [
        (a["id"], a["payment"], a["invoice"], a["cents"], w.day(a["n"])) for a in w.allocations])
    pay.executemany("INSERT INTO fees VALUES (?, ?, ?, ?, ?, ?)", [
        (f["id"], f["invoice"]["id"], f["invoice"]["account"]["id"], FEE, w.day(f["n"]), f["state"]) for f in w.fees])
    pay.executemany("INSERT INTO fee_credits VALUES (?, ?, ?, ?)", [(i, c, w.day(n), who) for i, c, n, who in w.credits])
    cards = s.store(SW, "bill_cards")
    cards.executemany("INSERT INTO receipts VALUES (?, ?, ?, ?, ?, ?)", [x[:6] for x in w.receipts])
    books = s.store(LS, "bill_books")
    books.executemany("INSERT INTO incoming VALUES (?, ?, ?, ?, 1, NULL)", [
        (x["id"], x["account"]["id"], x["cents"], x["upto"]) for x in w.invoices])
    books.executemany("INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, NULL)", [
        (e["id"], e["account"], e["month"], e["ref"]["id"], e["ref"]["cents"], w.day(e["n"])) for e in w.entries])
    rebates = s.store(LS, "bill_rebates")
    delivered = [(x["id"], x["account"]["id"], x["qty"] * x["cents"], w.day(x["day"])) for x in w.lines
                 if x["day"] < 0 and x["state"] == "ordered"]
    rebates.executemany("INSERT INTO deliveries VALUES (?, ?, ?, ?)", delivered)
    for n in range(FIRST_INVOICE, 1):
        if w.dom(n) != 1:
            continue
        start, totals = month_before(w.day(n)), {}
        for _, account, cents, day in delivered:
            if start <= day < w.day(n):
                totals[account] = totals.get(account, 0) + cents
        for account, turnover in sorted(totals.items()):
            if turnover >= 50000:
                rebates.execute("INSERT INTO rebates VALUES (?, ?, ?, ?)", (account, start[:7], turnover, turnover * 2 // 100))
                s.log("bill-rebates", "br-1", s.at(n - 1, "03:30") + 86400000, "INFO", "rebate",
                      "rebate given account=%s month=%s turnover=%d cents=%d" % (account, start[:7], turnover, turnover * 2 // 100))
    for conn in (acc, orders, inv, pay, cards, books, rebates):
        conn.commit()


def period_faults(w):
    """The invoices that took deliveries a second time, or skipped some: {invoice id: what happened}."""
    for account in w.accounts:
        if account["moved"] is None:
            continue
        mine = [x for x in w.invoices if x["account"] is account and x["kind"] == "month"]
        for before, after in zip(mine, mine[1:]):
            if before["upto"] == after["since"]:
                continue
            low, high = sorted((before["upto"], after["since"]))
            hit = [x for x in w.lines if x["account"] is account and x["kind"] == "goods" and x["state"] == "ordered"
                   and low <= w.day(x["day"]) < high]
            if hit:
                after["period"] = {"low": low, "high": high, "rows": hit, "before": before,
                                   "double": before["upto"] > after["since"]}
                for ident in [after["id"]] + [x["id"] for x in hit]:
                    w.s.mark(ident, "period-rec", *cleared(after["n"]))


def spoiled_ids(w):
    """The id of everything a fault has a hand in."""
    found = {x["id"] for x in w.lines if x["cents"] is not None and x["cents"] != x["right"]}
    found |= {i["id"] for x in w.lines if x["id"] in found for i in x["on"]}
    for x in w.invoices:
        if x.get("period"):
            found |= {x["id"], x["period"]["before"]["id"]} | {line["id"] for line in x["period"]["rows"]}
    for p in w.payments:
        if p["double"] or len(p["transfer"]["names"]) > 1:
            found |= {p["id"]} | {x["id"] for x in p["transfer"]["names"]}
    for f in w.fees:
        if f["wrong"]:
            found |= {f["id"], f["invoice"]["id"]}
    for e in w.entries:
        if e["lost"]:
            found |= {e["id"]} | {x["id"] for x in e["lost"]}
    return found


def billed(line):
    return [line["id"]] + [x["id"] for x in line["on"]]


def all_of(w, account):
    """The id of everything an account has."""
    return ([i for x in w.lines if x["account"] is account for i in billed(x)] +
            [p["id"] for p in w.payments if p["account"] == account["id"]] +
            [x["id"] for x in w.invoices if x["account"] is account])


def reports(w):
    """The numbered list of HB-2540: [(text, fault or None)], each from the records and with one thing behind it at most."""
    used = set()
    own = {}
    for x in w.invoices:
        own.setdefault(x["account"]["id"], []).append(x)

    def pick(rows, account=lambda row: row["account"]):
        row = next(row for row in rows if account(row)["id"] not in used)
        used.add(account(row)["id"])
        return row

    name = lambda a: "%s (%s)" % (a["name"], a["id"])
    product = lambda line: "%d x %s" % (line["qty"], line["product"])
    by_invoice = lambda x: x["account"]
    hand = {line["account"]["id"] for line in w.by_hand}
    used.update(hand)
    used.add(w.goodwill["account"]["id"])
    lines, spoiled = [], spoiled_ids(w)

    def add(text, fault=None, about=()):
        """about: the ids of all that a report with nothing behind it speaks of."""
        if fault is None and (not about or spoiled & set(about)):
            raise ValueError("C014: a report with nothing behind it names what is spoiled: %s" % text)
        lines.append((text, fault))

    wrong = [x for x in w.lines if x["cents"] is not None and x["cents"] != x["right"] and x["state"] == "ordered"]
    start = lambda line: w.day(line["account"]["start"])

    row = pick(x for x in wrong if x["on"] and x["account"]["start"] > 0)
    add("%s: %s of %s is on %s at %s each. The new price was agreed from %s, not before." % (
        name(row["account"]), product(row), w.day(row["day"]), row["on"][0]["id"], euro(row["cents"]), start(row)), "price")
    moved = [a for a in w.accounts if a["role"] in ("earlier", "later")]
    doubled = [x for x in w.invoices if x.get("period") and x["period"]["double"]]
    row = pick(doubled, by_invoice)
    add("%s: deliveries from %s on are on %s, and some of them were on %s already." % (
        name(row["account"]), row["period"]["low"], row["id"], row["period"]["before"]["id"]), "period")
    several = [a for a in w.accounts if a["role"] == "several" and a["story"]
               and any(f["wrong"] and f["invoice"] in a["story"]["names"] for f in w.fees)]
    row = pick(several, lambda a: a)
    fee = next(f for f in w.fees if f["wrong"] and f["invoice"] in row["story"]["names"])
    add("%s paid %s and %s together on %s and got a reminder for %s with 7.50 on top." % (
        name(row), row["story"]["names"][0]["id"], row["story"]["names"][1]["id"], w.day(row["story"]["n"]), fee["invoice"]["id"]),
        "several")
    halves = [a for a in w.accounts if a["role"] == "halves" and any(x["n"] < -20 for x in own.get(a["id"], []))]
    row = pick(halves, lambda a: a)
    old = next(x for x in own[row["id"]] if x["n"] < -20)
    add("%s: two bookings of %s from them on one day for %s. Surely one was taken twice?" % (
        name(row), euro(old["cents"] // 2), old["id"]),
        about=[old["id"]] + [p["id"] for p in w.payments if old in p["transfer"]["names"]])
    lost = [(e, x) for e in w.entries for x in e["lost"]]
    row = pick((p for p in lost if p[1]["kind"] == "month"), lambda p: p[1]["account"])
    add("Finance: %s of %s is nowhere in the books." % (row[1]["id"], name(row[1]["account"])), "books")
    dup = [p for p in w.payments if p["double"] and len(p["transfer"]["names"]) == 1]
    row = pick((p for p in dup if p["transfer"]["account"]["role"] == "dup"), lambda p: p["transfer"]["account"])
    add("Finance: the overview has %s of %s paid twice over. The bank statement shows one transfer." % (
        row["transfer"]["names"][0]["id"], name(row["transfer"]["account"])), "twice")
    row = pick((a for a in w.accounts if a.get("never") and any(f["invoice"] is a["never"] and not f["wrong"] for f in w.fees)),
               lambda a: a)
    add("%s: a reminder for %s with 7.50 on top, they want it taken off." % (name(row), row["never"]["id"]),
        about=[row["never"]["id"]] + [f["id"] for f in w.fees if f["invoice"] is row["never"]])
    row = pick(x for x in wrong if x["account"]["start"] > 0 and not x["on"])
    add("%s: the portal shows %s of %s at %s each. That is the price of %s on." % (
        name(row["account"]), product(row), w.day(row["day"]), euro(row["cents"]), start(row)), "price")
    missed = [x for x in w.invoices if x.get("period") and not x["period"]["double"]]
    row = pick(missed, by_invoice)
    last = dt.date.fromisoformat(row["period"]["high"]) - dt.timedelta(days=1)
    add("Sales: nothing that %s had from %s to %s is on any invoice." % (name(row["account"]), row["period"]["low"], last),
        "period")
    plain = [a for a in w.accounts if a["role"] == "plain"]
    rose = [x for x in w.lines if x["account"]["role"] == "plain" and x["day"] >= -14 and x["on"] and any(
        g["account"] == x["account"]["id"] and g["product"] == x["product"] and -45 < w.rel(g["from"]) < -15
        and g["cents"] == x["cents"] for g in w.agreements)]
    alike = lambda row: [i for x in w.lines if x["account"] is row["account"] and x["product"] == row["product"] and
                         x["day"] >= -14 for i in billed(x)]
    row = pick(x for x in rose if not spoiled & set(alike(x)))
    add("%s: %s costs %s since a while, it used to be less. Is that right?" % (
        name(row["account"]), row["product"], euro(row["cents"])),
        about=alike(row))
    half = [a for a in w.accounts if a.get("half_only")]
    row = pick(half, lambda a: a)
    add("Finance: %s shows %s as paid in full. We only ever saw half of it come in." % (
        name(row), row["story"]["names"][0]["id"]), "twice")
    row = pick(several, lambda a: a)
    add("%s: one transfer for two invoices on %s, and the portal still has %s as open." % (
        name(row), w.day(row["story"]["n"]), row["story"]["names"][1]["id"]), "several")
    row = pick((a for a in w.accounts if a.get("late") and any(f["invoice"] is a["late"]["names"][0] and not f["wrong"]
                                                                for f in w.fees)), lambda a: a)
    add("%s: paid %s on %s and were charged a late fee all the same." % (
        name(row), row["late"]["names"][0]["id"], w.day(row["late"]["n"])),
        about=[row["late"]["names"][0]["id"]] + [p["id"] for p in w.payments if p["transfer"] is row["late"]] +
        [f["id"] for f in w.fees if f["invoice"] is row["late"]["names"][0]])
    row = pick(x for x in wrong if x["on"] and x["account"]["start"] <= 0)
    add("%s: the delivery of %s is charged at %s for %s, which holds from %s." % (
        name(row["account"]), w.day(row["day"]), euro(row["cents"]), row["product"], start(row)), "price")
    row = pick((p for p in lost if p[0]["ref"] is not p[1]), lambda p: p[1]["account"])
    add("Finance: the books have %s owing %s for %s, their two invoices come to more." % (
        name(row[1]["account"]), euro(row[0]["ref"]["cents"]), row[0]["month"]), "books")
    row = pick((a for a in plain if a.get("nonumber")), lambda a: a)
    add("%s: paid %s for %s on %s and it still shows as open." % (
        name(row), euro(row["nonumber"][0]["cents"]), row["nonumber"][1]["id"], w.day(row["nonumber"][0]["n"])),
        about=[row["nonumber"][1]["id"]] + [p["id"] for p in w.payments if p["transfer"] is row["nonumber"][0]])
    row = pick(doubled, by_invoice)
    add("%s: %s and %s overlap, they are asked to pay the same crates of food two times." % (
        name(row["account"]), row["period"]["before"]["id"], row["id"]), "period")
    row = pick(several, lambda a: a)
    add("%s: 7.50 late fee, but they say everything was paid on %s with the button for all." % (
        name(row), w.day(row["story"]["n"])), "several")
    row = w.goodwill
    add("%s: there is 4.20 less on the account than the deliveries come to, what is that?" % name(row["account"]),
        about=all_of(w, row["account"]))
    row = pick(x for x in w.lines if x["state"] == "cancelled" and x["cents"] is not None and -13 <= x["day"] < 0
               and x["account"]["role"] == "plain" and x["id"] not in spoiled)
    add("%s: they cancelled %s for %s. Are they charged for it?" % (name(row["account"]), product(row), w.day(row["day"])),
        about=billed(row))
    return lines


def tracker(s, w, lines):
    listed = "\n".join("%d. %s" % (n, text) for n, (text, _) in enumerate(lines, 1))
    s.ticket(2540, "bug", "open", s.at(-3, "09:10"), "Account customers: invoices and payments that do not add up",
             "Offices, restaurants and our own finance people. One list, so that nothing gets lost.\n\n" + listed,
             [("Joris Feenstra", s.at(-3, "11:00"),
               "That is the e-invoice. bill-invoices 1.6.0 went out on %s and since then deliveries are on invoices twice and at "
               "odd prices." % s.day(LAYOUT_DAY)),
              ("Sanne de Wit", s.at(-2, "09:45"),
               "The late fees are because the reminders go every night now (HB-2548). They go before the money is in."),
              ("Sanne de Wit", s.at(-1, "17:20"), "I have put a few right by hand today, they are under my name. The rest I leave to "
               "somebody who sees why. Some on the list may be nothing at all.")], links=(2546, 2548))
    s.ticket(2541, "task", "done", s.at(-16, "10:00"), "Sales enters next month's prices itself",
             "No more lists on the last day of the month: an agreement goes in as soon as it is signed.",
             [("Mirela Dobre", s.at(AHEAD_DAY, "08:30"), "Open for sales from today.")])
    s.ticket(2542, "task", "done", s.at(-19, "14:00"), "Customers move their invoice day themselves",
             "Offices want it after their own payment run.",
             [("Mirela Dobre", s.at(MOVE_DAY, "07:50"), "In the portal from today.")])
    s.ticket(2543, "task", "done", s.at(-15, "09:00"), "The bank sends at noon as well",
             "So that an account that pays in the morning can order the same afternoon.",
             [("Sander Kuipers", s.at(BANK_DAY, "08:10"), "On from today. The bank says the evening file also has again what it "
               "had not settled at noon; we take each line once, so that is fine.")])
    s.ticket(2544, "task", "done", s.at(-14, "11:30"), "One button to pay all that is open",
             "Restaurants with two or three invoices open want one transfer.",
             [("Mirela Dobre", s.at(PAYALL_DAY, "08:40"), "Live. The transfer has in its text every invoice it names.")])
    s.ticket(2545, "task", "done", s.at(-20, "15:45"), "Catering orders are invoiced at once",
             "A party or a conference gets its own invoice, not a line in the month.",
             [("Sander Kuipers", s.at(EVENT_DAY, "08:00"), "Starts today.")])
    s.ticket(2546, "task", "open", s.at(-6, "10:30"), "Closing the period for the account customers",
             "On %s I take the invoices, adjustments, payments, late fees and books of the accounts as they stand then. What is "
             "wrong in them ends up in the closed period, and what is not in adjustments is not asked or given back." % s.day(6))
    s.ticket(2547, "task", "open", s.at(-4, "14:20"), "The card provider sends at noon too",
             "From %s on the provider sends what was paid at noon, and the evening file has the whole day." % s.day(CARD_DAY),
             [("Sander Kuipers", s.at(-1, "23:20"), "First day. I saw the same company card payment twice in the overview, have not "
               "looked further.")])
    s.ticket(2548, "task", "done", s.at(-12, "16:00"), "Reminders every night",
             "Once a week is too slow, finance wants them out on the day they are due.",
             [("Sanne de Wit", s.at(NIGHT_DAY, "09:00"), "Every night from today.")])
    s.ticket(2549, "task", "done", s.on("2026-02-13T09:00"), "Cash paid in at the bank is not taken",
             "Two restaurants pay in cash at the counter. Those lines have no reference and the job fell over the second one.",
             [("Sander Kuipers", s.on("2026-02-16T09:40"), "A file and a line number say which payment it is, that is all we need. "
               "The bank has one file a day and each payment is one line of it.")])


def releases(s):
    def out(job, repo, version, subject, by, staging, prod, *tags):
        s.deploy(job, "staging", s.at(staging, "14:00"), version, repo, subject, by, *tags)
        s.deploy(job, "prod", s.at(prod, "10:15"), version, repo, subject, by, *tags)

    out("bill-accounts", CO, "1.0.0", "accounts: offices and restaurants order on account", "Mirela Dobre", -80, -79)
    out("bill-orders", CO, "1.0.0", "orders: each account has its agreed prices", "Mirela Dobre", -79, -78)
    out("bill-invoices", SW, "1.0.0", "invoices: one a month for each account", "Sander Kuipers", -78, -77)
    out("bill-payments", SW, "1.0.0", "payments: the bank files and the reminders", "Sander Kuipers", -77, -76)
    out("bill-books", LS, "1.0.0", "books: what the accounts owe", "Noor Haddou", -77, -76)
    out("bill-cards", SW, "1.0.0", CARDS, "Sander Kuipers", -75, -74)
    out("bill-rebates", LS, "1.0.0", "rebates: two percent over a calendar month", "Noor Haddou", -74, -73)
    out("bill-orders", CO, "1.1.0", AGREED, "Mirela Dobre", -34, -33)
    out("bill-invoices", SW, "1.4.0", MONTH, "Sander Kuipers", -31, -30)
    out("bill-payments", SW, "1.1.0", CASH, "Sander Kuipers", -28, -27)
    out("bill-payments", SW, "1.2.0", WORDS, "Sander Kuipers", -25, -24)
    out("bill-books", LS, "1.1.0", AGAIN, "Noor Haddou", -22, -21)
    out("bill-accounts", CO, "1.1.0", MOVE, "Mirela Dobre", -17, -16)
    out("bill-invoices", SW, "1.5.0", EVENTS, "Sander Kuipers", -16, -15)
    out("bill-orders", CO, "1.2.0", AHEAD, "Mirela Dobre", -15, -14)
    out("bill-invoices", SW, "1.6.0", EBILL, "Sander Kuipers", -7, LAYOUT_DAY, "release-ebill")
    for job, key, value, day, who, why in (
            ("bill-orders", "sales_enters_ahead", True, AHEAD_DAY, "Mirela Dobre", "HB-2541"),
            ("bill-accounts", "invoice_day_in_portal", True, MOVE_DAY, "Mirela Dobre", "HB-2542"),
            ("bill-payments", "bank_noon_file", True, BANK_DAY, "Sander Kuipers", "HB-2543"),
            ("bill-accounts", "pay_all_button", True, PAYALL_DAY, "Mirela Dobre", "HB-2544"),
            ("bill-invoices", "event_invoices", True, EVENT_DAY, "Sander Kuipers", "HB-2545"),
            ("bill-payments", "remind_every", "night", NIGHT_DAY, "Sanne de Wit", "HB-2548"),
            ("bill-cards", "provider_noon_file", True, CARD_DAY, "Sander Kuipers", "HB-2547")):
        for env, before in (("staging", 2), ("prod", 0)):
            s.setting(job, env, s.at(day - before, "06:30"), key, value, who, why)


def build(s):
    w = World(s)
    the_accounts(w)
    the_prices(w)
    the_orders(w)
    the_invoices(w)
    period_faults(w)
    the_payments(w)
    the_reminders(w)
    the_books(w)
    goodwill(w)
    the_cards(w)
    day_lines(w)
    stores(w)
    s.sheet("refs", "payment,bankref\n" + "".join("%s,%s\n" % (p["id"], p["ref"] or "-") for p in w.payments if p["n"] >= BANK_DAY))
    s.sheet("again", "payment\n" + "".join("%s\n" % p["id"] for p in w.payments if p["double"]))
    lines = reports(w)
    tracker(s, w, lines)
    releases(s)

    def days(found):
        return s.day(min(found))

    wrong = [x for x in w.lines if x["cents"] is not None and x["cents"] != x["right"]]
    first = min(x["day"] for x in wrong)  # its price was written the evening before
    s.fault("price", (CO, AGREED, [_PRICE]), (s.day(first - 1), s.day(first)), ("price-rec", "price-log"))
    # a delivery on no invoice is a record that is missing: the run that skipped it, or the day of the delivery
    skipped = [line["day"] for x in w.invoices if x.get("period") and not x["period"]["double"] for line in x["period"]["rows"]]
    s.fault("period", (SW, MONTH, [_RUN]), (days([x["n"] for x in w.invoices if x.get("period")]), days(skipped)),
            ("period-rec", "period-log"))
    s.fault("twice", (SW, CASH, [_TAKE]), days([p["n"] for p in w.payments if p["double"]]), ("dup-rec", "dup-log"))
    s.fault("several", (SW, WORDS, [_MATCH]), days([p["n"] for p in w.payments if len(p["transfer"]["names"]) > 1]),
            ("several-rec", "several-log"))
    # an invoice that is in the books no more: the run that wrote over its entry, or the day of the invoice
    s.fault("books", (LS, AGAIN, [_BOOK]), (days([e["n"] for e in w.entries if e["lost"]]),
                                            days([x["n"] for e in w.entries for x in e["lost"]])), ("books-rec", "books-log"))
    s.lead("ebill", "the e-invoice release, bill-invoices 1.6.0", r"e-?invoice|1\.6\.0",
           ["before-layout", "clears-ebill", "release-ebill"])
    s.lead("nightly", "reminders every night, HB-2548", r"night|remind|2548", ["before-nightly", "clears-nightly"])
    s.neighbour(SW, CARDS)
    for number, (_, behind) in enumerate(lines, 1):
        s.report(number, behind)

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "books": {
        **dict.fromkeys((-681, -665), "the day an account was opened"),
        -51: "the start of the period an old invoice covers",
        -11: "an invoice booked rightly; a later run wrote over that entry",
    },
    "period": {
        **dict.fromkeys((-688, -675), "the day an account was opened"),
        -10: "the change of an invoice day as the customer asked, rightly recorded",
    },
    "price": {
        **dict.fromkeys((-697, -668), "the day an account was opened"),
        -35: "the start of the period an invoice covers",
        -4: "an invoice made after the first wrong price",
    },
    "several": {
        **dict.fromkeys((-667, -659), "the day an account was opened"),
        **dict.fromkeys((-81, -51), "an old invoice and the period it covers, right when issued, paid later"),
        **dict.fromkeys((-6, -1), "a fee written after the first wrong matching"),
    },
    "twice": {
        **dict.fromkeys((-679, -698), "the day an account was opened"),
        **dict.fromkeys((-48, -17), "the invoice and its period, rightly issued; a payment of it was booked twice later"),
    },
}
