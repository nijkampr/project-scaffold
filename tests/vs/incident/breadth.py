"""The bulk of the three repos: families of small modules (markets, banks, tax tables, file formats).

A module is a list of rules picked from a pool, each with its own figures. Every module has a test file whose
expected values come from running the module, and a doc page with the same figures. A module also has a past: it
starts with two rules, gets the others one commit at a time and then has figures changed, so the history reads
like work done over a year.
"""
from rng import Stream

# Each rule: key, the figures (name, low, high, step), the function body, the doc sentence and the commit wording.
AMOUNT_RULES = [
    ("minimum", [("MINIMUM_MINOR", 20, 90, 5)],
     "    if fee < MINIMUM_MINOR:\n        return MINIMUM_MINOR\n    return fee\n",
     "The result is never below {MINIMUM_MINOR} minor units.", "a minimum"),
    ("percentage", [("PERCENT_BASIS", 30, 290, 10)],
     "    return fee + order['amount_minor'] * PERCENT_BASIS // 10000\n",
     "{PERCENT_BASIS} basis points of the order amount are added.", "a percentage part"),
    ("per_item", [("PER_ITEM_MINOR", 2, 25, 1), ("FREE_ITEMS", 1, 4, 1)],
     "    extra = max(0, order['items'] - FREE_ITEMS)\n    return fee + extra * PER_ITEM_MINOR\n",
     "Each item above {FREE_ITEMS} adds {PER_ITEM_MINOR} minor units.", "a price per item"),
    ("weekend", [("WEEKEND_MINOR", 10, 150, 5)],
     "    if order['weekday'] >= 5:\n        return fee + WEEKEND_MINOR\n    return fee\n",
     "Saturday and Sunday orders pay {WEEKEND_MINOR} minor units more.", "a weekend surcharge"),
    ("heavy", [("WEIGHT_LIMIT_G", 2000, 20000, 500), ("HEAVY_STEP_G", 500, 2000, 250), ("HEAVY_MINOR", 25, 120, 5)],
     "    over = order['weight_g'] - WEIGHT_LIMIT_G\n    if over <= 0:\n        return fee\n"
     "    steps = (over + HEAVY_STEP_G - 1) // HEAVY_STEP_G\n    return fee + steps * HEAVY_MINOR\n",
     "Above {WEIGHT_LIMIT_G} g every started {HEAVY_STEP_G} g adds {HEAVY_MINOR} minor units.", "weight steps"),
    ("remote", [("REMOTE_FROM", 70, 89, 1), ("REMOTE_MINOR", 50, 400, 10)],
     "    area = order['postcode'][:2]\n    if area.isdigit() and int(area) >= REMOTE_FROM:\n"
     "        return fee + REMOTE_MINOR\n    return fee\n",
     "Postcodes starting with {REMOTE_FROM} or higher add {REMOTE_MINOR} minor units.", "a remote area surcharge"),
    ("volume", [("VOLUME_FROM_MINOR", 20000, 90000, 5000), ("VOLUME_PERCENT_OFF", 5, 30, 1)],
     "    if order['amount_minor'] >= VOLUME_FROM_MINOR:\n        return fee * (100 - VOLUME_PERCENT_OFF) // 100\n"
     "    return fee\n",
     "Orders from {VOLUME_FROM_MINOR} minor units get {VOLUME_PERCENT_OFF} percent off.", "a volume discount"),
    ("late", [("CUT_OFF_HOUR", 15, 22, 1), ("LATE_MINOR", 10, 80, 5)],
     "    if order['hour'] >= CUT_OFF_HOUR:\n        return fee + LATE_MINOR\n    return fee\n",
     "Orders placed at {CUT_OFF_HOUR}:00 or later pay {LATE_MINOR} minor units more.", "a late order surcharge"),
    ("charity", [("CHARITY_PERCENT", 10, 60, 5)],
     "    if order['category'] == 'charity':\n        return fee * CHARITY_PERCENT // 100\n    return fee\n",
     "Charity orders pay {CHARITY_PERCENT} percent of the fee.", "the charity rate"),
    ("cap", [("CAP_MINOR", 600, 2500, 50)],
     "    return min(fee, CAP_MINOR)\n",
     "The result is capped at {CAP_MINOR} minor units.", "a cap"),
    ("step", [("ROUND_TO_MINOR", 5, 10, 5)],
     "    return (fee + ROUND_TO_MINOR - 1) // ROUND_TO_MINOR * ROUND_TO_MINOR\n",
     "The result is rounded up to a multiple of {ROUND_TO_MINOR} minor units.", "rounding up to a step"),
]

CHECK_RULES = [
    ("postcode", [("POSTCODE_MIN", 3, 5, 1), ("POSTCODE_MAX", 6, 9, 1)],
     "    code = order['postcode'].replace(' ', '')\n    if not POSTCODE_MIN <= len(code) <= POSTCODE_MAX:\n"
     "        problems.append('postcode length')\n",
     "A postcode has {POSTCODE_MIN} to {POSTCODE_MAX} characters.", "the postcode length"),
    ("largest", [("LARGEST_MINOR", 100000, 900000, 10000)],
     "    if order['amount_minor'] > LARGEST_MINOR:\n        problems.append('amount too large')\n",
     "Orders above {LARGEST_MINOR} minor units are refused.", "the largest amount"),
    ("smallest", [("SMALLEST_MINOR", 50, 500, 10)],
     "    if order['amount_minor'] < SMALLEST_MINOR:\n        problems.append('amount too small')\n",
     "Orders below {SMALLEST_MINOR} minor units are refused.", "the smallest amount"),
    ("items", [("MOST_ITEMS", 20, 90, 5)],
     "    if order['items'] > MOST_ITEMS:\n        problems.append('too many items')\n",
     "An order holds at most {MOST_ITEMS} items.", "an item limit"),
    ("weight", [("MOST_WEIGHT_G", 20000, 40000, 1000)],
     "    if order['weight_g'] > MOST_WEIGHT_G:\n        problems.append('too heavy')\n",
     "A parcel weighs at most {MOST_WEIGHT_G} g.", "a weight limit"),
    ("night", [("CLOSED_FROM_HOUR", 0, 2, 1), ("CLOSED_UNTIL_HOUR", 4, 6, 1)],
     "    if CLOSED_FROM_HOUR <= order['hour'] < CLOSED_UNTIL_HOUR:\n        problems.append('closed for the night')\n",
     "No orders from {CLOSED_FROM_HOUR}:00 until {CLOSED_UNTIL_HOUR}:00.", "a night window"),
    ("digits", [("REFERENCE_DIGITS", 6, 12, 1)],
     "    reference = order.get('reference', '')\n    if reference and len(reference) != REFERENCE_DIGITS:\n"
     "        problems.append('reference length')\n",
     "A shopper reference, when given, has {REFERENCE_DIGITS} characters.", "a reference length"),
    ("digit_sum", [("SUM_MODULUS", 7, 11, 1)],
     "    digits = [int(c) for c in order.get('reference', '') if c.isdigit()]\n"
     "    if digits and sum(digits[:-1]) % SUM_MODULUS != digits[-1] % SUM_MODULUS:\n"
     "        problems.append('reference check digit')\n",
     "The last digit of a reference checks the others, modulo {SUM_MODULUS}.", "a check digit"),
    ("points", [("MOST_POINT_ITEMS", 2, 8, 1)],
     "    if order.get('pickup_point') and order['items'] > MOST_POINT_ITEMS:\n"
     "        problems.append('too large for a pickup point')\n",
     "A pickup point takes orders of at most {MOST_POINT_ITEMS} items.", "a pickup point limit"),
]

RECORD_RULES = [
    ("name", [("NAME_WIDTH", 18, 40, 1)],
     "    record['name'] = ' '.join(record['name'].split())[:NAME_WIDTH].upper()\n",
     "Names are upper case and cut at {NAME_WIDTH} characters.", "the name width"),
    ("reference", [("REFERENCE_WIDTH", 12, 24, 1)],
     "    record['reference'] = record['reference'].rjust(REFERENCE_WIDTH, '0')[-REFERENCE_WIDTH:]\n",
     "References are {REFERENCE_WIDTH} wide, filled with zeros on the left.", "the reference width"),
    ("amount_text", [("AMOUNT_WIDTH", 10, 15, 1)],
     "    units, cents = divmod(record['amount_minor'], 100)\n"
     "    record['amount'] = ('%d,%02d' % (units, cents)).rjust(AMOUNT_WIDTH)\n",
     "Amounts are written with a decimal comma, {AMOUNT_WIDTH} wide.", "the amount column"),
    ("currency", [("CURRENCY_WIDTH", 3, 4, 1)],
     "    record['currency'] = record['currency'].strip().upper().ljust(CURRENCY_WIDTH)\n",
     "The currency column is {CURRENCY_WIDTH} wide.", "the currency column"),
    ("date", [("YEAR_DIGITS", 2, 4, 2)],
     "    year, month, day = record['date'].split('-')\n    record['date'] = day + month + year[-YEAR_DIGITS:]\n",
     "Dates are day, month and a year of {YEAR_DIGITS} digits.", "the date layout"),
    ("description", [("DESCRIPTION_WIDTH", 20, 60, 5)],
     "    text = record.get('description', '')\n"
     "    record['description'] = text.replace(';', ' ')[:DESCRIPTION_WIDTH]\n",
     "Descriptions have no semicolon and at most {DESCRIPTION_WIDTH} characters.", "the description field"),
    ("checksum", [("CHECKSUM_MODULUS", 89, 997, 1)],
     "    total = sum(ord(c) for c in record['reference']) + record['amount_minor']\n"
     "    record['check'] = '%03d' % (total % CHECKSUM_MODULUS)\n",
     "Each line ends in a check value, modulo {CHECKSUM_MODULUS}.", "a check value"),
    ("priority", [("PRIORITY_FROM_MINOR", 100000, 900000, 50000)],
     "    record['priority'] = 'H' if record['amount_minor'] >= PRIORITY_FROM_MINOR else 'N'\n",
     "Amounts from {PRIORITY_FROM_MINOR} minor units are marked high priority.", "a priority mark"),
    ("batch", [("LINES_PER_BATCH", 50, 500, 25)],
     "    record['batch'] = '%04d' % (record.get('line', 0) // LINES_PER_BATCH + 1)\n",
     "A batch holds {LINES_PER_BATCH} lines.", "batch numbers"),
]

SAMPLES = [
    {"amount_minor": 1850, "items": 2, "weight_g": 900, "postcode": "1012AB", "weekday": 1, "hour": 11,
     "category": "retail", "reference": "1234567", "pickup_point": False},
    {"amount_minor": 64500, "items": 14, "weight_g": 12500, "postcode": "8711CD", "weekday": 5, "hour": 19,
     "category": "retail", "reference": "", "pickup_point": True},
    {"amount_minor": 240, "items": 1, "weight_g": 31000, "postcode": "99", "weekday": 6, "hour": 3,
     "category": "charity", "reference": "998877665544", "pickup_point": False},
    {"amount_minor": 512000, "items": 55, "weight_g": 4300, "postcode": "3511 XY", "weekday": 3, "hour": 23,
     "category": "charity", "reference": "20260311", "pickup_point": True},
    {"amount_minor": 30000, "items": 5, "weight_g": 22000, "postcode": "7511", "weekday": 0, "hour": 0,
     "category": "retail", "reference": "4711471147", "pickup_point": True},
    {"amount_minor": 99900, "items": 30, "weight_g": 2000, "postcode": "89100", "weekday": 4, "hour": 16,
     "category": "retail", "reference": "000000", "pickup_point": False},
]
RECORD_SAMPLES = [
    {"reference": "INV20260311", "amount_minor": 129950, "name": "Fietsenmakerij  De Spaak", "date": "2026-03-11",
     "currency": "eur", "description": "weekly payout; week 11", "line": 3},
    {"reference": "7", "amount_minor": 5, "name": "Kaas", "date": "2025-12-01", "currency": " gbp ",
     "description": "correction", "line": 612},
    {"reference": "REF-000000000000000000000000001", "amount_minor": 1000000,
     "name": "A very long registered trading name of a cooperative", "date": "2026-01-31", "currency": "SEK",
     "description": "settlement of the month of January for all marketplace sellers of the group", "line": 49},
    {"reference": "PAY88213", "amount_minor": 45005, "name": "Bakkerij Noord", "date": "2026-02-28",
     "currency": "Eur", "description": "payout", "line": 1200},
    {"reference": "000123456789", "amount_minor": 100, "name": "  Studio  Vlinder ", "date": "2025-09-09",
     "currency": "dkk", "description": "fee refund; manual", "line": 0},
]

KINDS = {
    "amount": (AMOUNT_RULES, SAMPLES),
    "check": (CHECK_RULES, SAMPLES),
    "record": (RECORD_RULES, RECORD_SAMPLES),
}


class Family:
    def __init__(self, repo, package, folder, kind, title, names, base_minor=0):
        self.repo, self.package, self.folder = repo, package, folder
        self.kind, self.title, self.names, self.base_minor = kind, title, names, base_minor


FAMILIES = [
    Family("checkout-api", "checkout_api", "markets", "check", "Order checks for the market",
           "nl be de fr at ie es it pt fi se dk pl lu cz sk si ee lv lt hr gr ro bg no ch gb".split()),
    Family("checkout-api", "checkout_api", "methods", "amount", "Surcharge of the payment method",
           "card ideal bancontact sepa paypal klarna sofort giropay eps blik swish trustly applepay googlepay "
           "giftcard payconiq multibanco przelewy twint mobilepay".split(), 25),
    Family("checkout-api", "checkout_api", "carriers", "amount", "Shipping price of the carrier",
           "postnl dhl dpd gls ups fedex bpost colissimo correos inpost budbee trunkrs homerr instabox mondialrelay asendia".split(), 395),
    Family("settlement-worker", "settlement_worker", "banks", "record", "Payout file line for the bank",
           "abn ing rabo bunq knab triodos asn sns kbc belfius bnp commerz deutsche n26 nordea seb handels "
           "danske santander unicredit erste".split()),
    Family("settlement-worker", "settlement_worker", "fees", "amount", "Settlement fee for the market",
           "nl be de fr at ie es it pt fi se dk pl lu cz sk si ee lv".split(), 15),
    Family("settlement-worker", "settlement_worker", "reports", "record", "Report line",
           "daily weekly monthly payouts refunds chargebacks fees vat "
           "merchants disputes holds reserves aging exceptions".split()),
    Family("ledger-service", "ledger_service", "accounts", "check", "Booking limits of the account group",
           "cash merchant platform fee vat reserve dispute refund suspense clearing fx carrier provider "
           "writeoff rounding deposit escrow tips giftcard marketplace".split()),
    Family("ledger-service", "ledger_service", "tax", "amount", "Tax to book for the market",
           "nl be de fr at ie es it pt fi se dk pl lu cz sk si ee lv lt hr".split(), 0),
    Family("ledger-service", "ledger_service", "exports", "record", "Export line for the accounting package",
           "exact twinfield afas snelstart moneybird xero quickbooks sage datev netsuite odoo yuki".split()),
]


def _figure(stream, spec):
    name, low, high, step = spec
    return name, low + step * stream.between(0, (high - low) // step)


class Module:
    def __init__(self, family, name, seed):
        self.family, self.name = family, name
        stream = Stream(seed, "module", family.repo, family.folder, name)
        pool, self.samples = KINDS[family.kind]
        self.rules = stream.sample(pool, stream.between(5, min(8, len(pool))))
        self.figures = dict(_figure(stream, spec) for rule in self.rules for spec in rule[1])
        self.stream = stream
        base = "%s/%s" % (family.package, family.folder)
        self.code_path = "%s/%s.py" % (base, name)
        self.test_path = "tests/test_%s_%s.py" % (family.folder, name)
        self.doc_path = "docs/%s/%s.md" % (family.folder, name)

    def code(self, count, figures):
        family = self.family
        rules = self.rules[:count]
        out = ['"""%s %s."""\n' % (family.title, self.name), "\n"]
        for rule in rules:
            out += ["%s = %d\n" % (spec[0], figures[spec[0]]) for spec in rule[1]]
        second = {"amount": "fee, order", "check": "order, problems", "record": "record"}[family.kind]
        for rule in rules:
            out.append('\n\ndef rule_%s(%s):\n    """%s"""\n' % (rule[0], second, rule[3].format(**figures)))
            out.append(rule[2])
        names = ["rule_%s" % rule[0] for rule in rules]
        out.append("\n\nRULES = (\n%s)\n" % "".join("    %s,\n" % name for name in names))
        if family.kind == "amount":
            out.append("\n\ndef apply(order):\n    fee = %d\n    for rule in RULES:\n"
                       "        fee = rule(fee, order)\n    return fee\n" % family.base_minor)
        elif family.kind == "check":
            out.append("\n\ndef apply(order):\n    problems = []\n    for rule in RULES:\n"
                       "        rule(order, problems)\n    return problems\n")
        else:
            out.append("\n\ndef apply(record):\n    line = dict(record)\n    for rule in RULES:\n"
                       "        rule(line)\n    return line\n")
        return "".join(out)

    def test(self, count, figures):
        code = self.code(count, figures)
        space = {}
        exec(compile(code, self.code_path, "exec"), space)  # our own generated module
        out = ["import unittest\n\nfrom %s.%s import %s as module\n\n" %
               (self.family.package, self.family.folder, self.name),
               "\nclass %sTest(unittest.TestCase):\n" % self.name.title()]
        for index, sample in enumerate(self.samples):
            expected = space["apply"](dict(sample))
            out.append("    def test_sample_%d(self):\n        given = {\n" % (index + 1))
            out += ["            %r: %r,\n" % item for item in sample.items()]
            out.append("        }\n        self.assertEqual(module.apply(given), %r)\n\n" % (expected,))
        out.append("\nif __name__ == \"__main__\":\n    unittest.main()\n")
        return "".join(out)

    def doc(self, count, figures):
        lines = ["# %s %s" % (self.family.title, self.name), "",
                 "The rules run in this order. Figures are in the module, in the same order.", ""]
        lines += ["%d. %s" % (i + 1, rule[3].format(**figures)) for i, rule in enumerate(self.rules[:count])]
        space = {}
        exec(compile(self.code(count, figures), self.code_path, "exec"), space)  # our own generated module
        lines += ["", "## Worked examples", "", "| Input | Result |", "|---|---|"]
        for sample in self.samples:
            shown = ("reference", "amount_minor") if self.family.kind == "record" else (
                "amount_minor", "items", "weight_g", "postcode")
            given = ", ".join("%s %s" % (key, sample[key]) for key in shown)
            result = space["apply"](dict(sample))
            if self.family.kind == "record":
                result = " / ".join(str(result[key]).strip() for key in ("reference", "name", "amount", "check")
                                    if key in result and result[key] != sample.get(key))
            elif self.family.kind == "check":
                result = ", ".join(result) or "accepted"
            lines.append("| %s | %s |" % (given, result))
        return "\n".join(lines) + "\n"

    def files(self, count, figures):
        return {self.code_path: self.code(count, figures), self.test_path: self.test(count, figures),
                self.doc_path: self.doc(count, figures)}

    def history(self, commits):
        """A list of (subject, files), one per commit: the module added, grown rule by rule and then tuned."""
        figures = dict(self.figures)
        scope = "%s(%s)" % (self.family.folder, self.name)
        start = max(2, len(self.rules) - (commits - 1))
        steps = [("%s: add %s" % (self.family.folder, self.name), self.files(start, figures))]
        for count in range(start + 1, len(self.rules) + 1):
            steps.append(("%s: %s" % (scope, self.rules[count - 1][4]), self.files(count, figures)))
        specs = [spec for rule in self.rules for spec in rule[1]]
        while len(steps) < commits:
            name, low, high, step = self.stream.pick(specs)
            old = figures[name]
            new = low + step * self.stream.between(0, (high - low) // step)
            if new == old:
                new = old + step if old + step <= high else old - step
            figures[name] = new
            word = "raise" if new > old else "lower"
            label = name.lower().replace("_minor", "").replace("_", " ")
            steps.append(("%s: %s %s to %d" % (scope, word, label, new), self.files(len(self.rules), figures)))
        return steps


def modules(repo, seed):
    return [Module(family, name, seed) for family in FAMILIES if family.repo == repo for name in family.names]


def registry(family, names):
    """The package file of a family: the modules that exist so far."""
    lines = ['"""%s: one module each."""' % family.title, ""]
    lines += ["from %s.%s import %s" % (family.package, family.folder, name) for name in sorted(names)]
    lines += ["", "MODULES = {"] + ["    %r: %s," % (name, name) for name in sorted(names)] + ["}", ""]
    lines += ["", "def get(name):", "    return MODULES[name]", ""]
    return "\n".join(lines)
