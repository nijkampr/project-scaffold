"""An order can go out in several boxes since day -8. Each box has the order's number with a box number behind it
(TC48120935-2), and the parcel count takes everything after the dash for a second read of the label (TC48120935-R1).
The new tariff for Portugal, a day earlier, is the false lead."""
import re

SW = "settlement-worker"
MODULES = [
    (SW, "carrier_payouts", "carrier-payouts", "pays the carriers for the parcels they bring to a depot"),
    (SW, "pickup_payouts", "pickup-payouts", "pays the pickup points for the parcels they take in"),
]
_CARRIER = ["settlement_worker/carrier_payouts/%s.py" % name for name in
            ("__init__", "store", "parcels", "build", "send", "__main__")]
_PICKUP = ["settlement_worker/pickup_payouts/%s.py" % name for name in ("__init__", "store", "day")]
_FAULT = "scans: a label that is read twice counts once"
_FIRST = "carriers: a payout per depot and day"
_NEIGHBOUR = "tills: the same label twice"
COMMITS = [
    (SW, "2026-01-14T10:20", "Sander Kuipers", _FIRST,
     _CARRIER + ["config/carrier_payouts.json", "docs/carrier_payouts.md", "tests/test_carrier_payouts.py"]),
    (SW, "2026-02-11T13:45", "Mirela Dobre", "pickup points: a statement per day",
     _PICKUP + ["docs/pickup_payouts.md", "tests/test_pickup_payouts.py"]),
    (SW, "2026-02-26T15:10", "Sander Kuipers", _FAULT, [
        ("settlement_worker/carrier_payouts/parcels.py",
         '    """What a scanned code stands for."""\n    return code\n',
         '    """What a scanned code stands for, however often it was read."""\n    return code.split("-")[0]\n'),
        ("docs/carrier_payouts.md", "- Every read of a label at the depot door is a row in `scans`.\n",
         "- Every read of a label at the depot door is a row in `scans`. A scanner that has seen the label before adds that to\n"
         "  the code: `TC48120935`, then `TC48120935-R1`, `TC48120935-R2`. That is one parcel.\n"),
        ("tests/test_carrier_payouts.py", "    def test_an_open_payout_is_made",
         "    def test_a_label_that_is_read_twice_counts_once(self):\n"
         "        scan(self.conn, \"ams\", \"TC10000001\", \"TC10000001-R1\", \"TC10000001-R2\", \"TC10000002\")\n"
         "        self.assertEqual(build.build(self.conn, \"ams\", DAY, 142)[\"parcels\"], 2)\n\n"
         "    def test_an_open_payout_is_made"),
    ]),
    (SW, "2026-03-02T09:35", "Mirela Dobre", _NEIGHBOUR, [
        ("settlement_worker/pickup_payouts/day.py", "import logging\n", "import logging\nimport re\n"),
        ("settlement_worker/pickup_payouts/day.py", "def parcel_of(label):\n    return label\n",
         "def parcel_of(label):\n    return re.sub(r\"-\\w+$\", \"\", label)\n"),
        ("docs/pickup_payouts.md", "a row in `arrivals`. At",
         "a row in `arrivals`. The tills get the software of the depot "
         "scanners in\nApril, and then a label that is read again has `-R1`, `-R2` behind it. At"),
        ("tests/test_pickup_payouts.py", "\n\nif __name__",
         "\n    def test_the_same_label_twice(self):\n"
         "        self.take(\"P-031\", \"TC10000001\", \"TC10000001-R1\")\n"
         "        self.assertEqual(day.close(self.conn, \"2026-02-10\")[0][\"parcels\"], 1)\n\n\nif __name__"),
    ]),
]
OBVIOUS = ("lis", "payout", "tariff", "amount", "wrong", "short", "error", "warn")
GIVEAWAY = (r'split\("-"\)', r"-\\w\+\$", r"label that is read twice", r"which box it is")
SOURCES = {
    "cause": [("HB-2412", r"a dash and which box it is"), ("settlement-worker/docs/carrier_payouts.md", r"`TC48120935-R1`"),
              ("records:settlement-worker/carrier_payouts", r"TC\d+-2'"), ("logs:carrier-payouts", r"payout built")],
    "repair": [("HB-2410", r"before the next one goes out"),
               ("settlement-worker/docs/carrier_payouts.md", r"## Putting a payout right")],
    "sibling": [("settlement-worker/docs/pickup_payouts.md", r"`-R1`, `-R2` behind it"),
                ("records:settlement-worker/pickup_payouts", r"TC\d+-2'")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`ruled_out`"), ("HB-2410", r"new tariff for Portugal")],
}
REPAIRS = {"carrier_payouts": ("payouts", "corrections")}
NIGHTLY = [(SW, "02:10", "python3 -m settlement_worker.carrier_payouts --store {carrier_payouts} build --day {today}"),
           (SW, "23:30", "python3 -c \"import sys; from settlement_worker.pickup_payouts import day, store; "
            "day.close(store.connect(sys.argv[1]), sys.argv[2])\" {pickup_payouts} {today}")]
OTHER_HOURS = ("06:00",)  # the transfer of a Monday

RATES = {"ams": 142, "ant": 138, "bru": 138, "lis": 135, "opo": 131}
NEW_RATES = {"lis": 128, "opo": 125}
A_DAY = {"ams": 420, "ant": 150, "bru": 210, "lis": 380, "opo": 190}
BOXES = {"lis": 14, "ams": 2, "ant": 1}  # percent of the orders in more than one box, since day -8
POINTS = ("P-012", "P-031", "P-044", "P-058", "P-073")
FIRST_DAY, BOXES_FROM = -15, -8


def right(codes):
    return len({re.sub(r"-R\d+$", "", code) for code in codes})


def faulty(codes):
    return len({code.split("-")[0] for code in codes})


def labels(r, day, percent, many):
    """The labels of a number of orders, as they are printed."""
    found, seen = [], set()
    for number in range(many):
        order = "TC%08d" % r.between(20000000, 89999999)
        if order in seen:
            continue
        seen.add(order)
        boxed = percent and day >= BOXES_FROM and (number == 7 or r.chance(percent / 100))
        found += ["%s-%d" % (order, box) for box in range(1, r.between(2, 4) + 1)] if boxed else [order]
    return found


def carriers(s):
    store, spoiled = s.store(SW, "carrier_payouts"), []
    number = s.stream("scan ids").between(610000, 690000)
    for day in range(FIRST_DAY, 1):
        weekday = (day + 4) % 7  # the hand-out is a Friday: 0 is a Monday
        if weekday == 6:
            continue
        for depot in sorted(RATES):
            r = s.stream("scans", day, depot)
            many = A_DAY[depot] * (30 if weekday == 5 else 100) * r.between(90, 110) // 10000
            codes = []
            for label in labels(r, day, BOXES.get(depot, 0), many):
                codes.append(label)
                if r.chance(0.06):
                    codes += ["%s-R%d" % (label, again) for again in range(1, r.between(1, 2) + 1)]
            open_at, times = s.at(day, "05:30"), []
            for code in codes:
                times.append((open_at + r.between(0, 10 * 3600 * 1000), code))
            times = sorted(t for t in times if t[0] <= s.end)
            for ms, code in times:
                number += r.between(1, 3)
                ident, tour = "S-%d" % number, "%s-%02d" % (depot.upper(), 1 + (ms - open_at) // 1300000 % 24)
                store.execute("INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?)",
                              (ident, depot, s.day(day), tour, code, s.stamp(ms)))
                box = re.search(r"-\d(-R\d)?$", code)
                s.log("carrier-payouts", "cp-1" if depot in ("ams", "ant", "bru") else "cp-2", ms + r.between(20, 900),
                      "INFO",
                      "scans", "scan taken scan=%s depot=%s tour=%s code=%s" % (ident, depot, tour, code),
                      *(["fault-line"] if box else []))
            if day == 0:
                continue
            codes = [code for _, code in times]
            rate = NEW_RATES.get(depot, RATES[depot]) if day >= -9 else RATES[depot]
            ident, paid = "CP-%s-%s" % (depot, s.day(day).replace("-", "")), faulty(codes)
            monday = next(m for m in (-11, -4, 3) if m > day)
            sent = monday < 0
            store.execute("INSERT INTO payouts VALUES (?, ?, ?, ?, ?, ?, ?, ?)", (
                ident, depot, s.day(day), paid, rate, paid * rate, "sent" if sent else "open",
                s.day(monday) if sent else None))
            wrong = paid != right(codes)
            tags = ["spoiled"] if wrong else []
            if day >= -9 and (depot in NEW_RATES or wrong):
                tags.append("tariff")  # made at the new rate and right, or wrong at the old one
            s.mark(ident, *tags)
            spoiled += [day] if wrong else []
            s.log("carrier-payouts", "cp-1", s.at(day + 1, "02:10") + r.between(900, 90000), "INFO", "build",
                  "payout built payout=%s scans=%d parcels=%d rate=%d amount=%d" % (ident, len(codes), paid, rate,
                                                                                    paid * rate),
                  *(["fault-line"] if wrong else []) + (["tariff"] if "tariff" in tags else []))
    for monday in (-11, -4):
        for depot, cents in store.execute("SELECT depot, SUM(amount_cents) FROM payouts WHERE sent_on = ? GROUP BY depot "
                                          "ORDER BY depot", (s.day(monday),)).fetchall():
            s.log("carrier-payouts", "cp-1", s.at(monday, "06:00") + s.stream("sent", monday, depot).between(400,
                9000), "INFO",
                  "send", "transfer sent depot=%s amount=%d" % (depot, cents),
                  *(["tariff"] if depot in NEW_RATES and monday == -4 else []))  # the first one after it, off by the boxes
    r = s.stream("corrections")
    for depot, day in (("ams", -14), ("bru", -13), ("lis", -13), ("ams", -7)):
        payout = "CP-%s-%s" % (depot, s.day(day).replace("-", ""))
        store.execute("INSERT INTO corrections VALUES (?, ?, 0, ?, ?, ?)", (
            "CC-%s-1" % payout[3:], payout, -r.between(4, 60) * 50, "damaged on the way",
            s.day(-4) if day < -11 else None))
    store.commit()
    return spoiled


def pickups(s):
    store = s.store(SW, "pickup_payouts")
    number = s.stream("arrival ids").between(210000, 260000)
    for day in range(FIRST_DAY, 1):
        r = s.stream("arrivals", day)
        taken = {point: labels(r, day, 6 if point == "P-044" else 0, r.between(18, 46)) for point in POINTS}
        for point, codes in sorted(taken.items()):
            for ms, code in sorted((s.at(day, "08:30") + r.between(0, 9 * 3600 * 1000), code) for code in codes):
                if ms > s.end:
                    continue
                number += r.between(1, 4)
                store.execute("INSERT INTO arrivals VALUES (?, ?, ?, ?, ?)",
                              ("A-%d" % number, point, s.day(day), code, s.stamp(ms)))
                s.log("pickup-payouts", "pp-1", ms + r.between(20, 600), "INFO", "tills",
                      "parcel taken in arrival=A-%d point=%s label=%s" % (number, point, code))
            if day < 0:
                store.execute("INSERT INTO statements VALUES (?, ?, ?, ?, ?)", (
                    "PS-%s-%s" % (point, s.day(day).replace("-", "")), point, s.day(day), len(codes), 45 * len(codes)))
                s.log("pickup-payouts", "pp-1", s.at(day, "23:30") + r.between(400, 4000), "INFO", "day",
                      "day closed point=%s parcels=%d amount=%d" % (point, len(codes), 45 * len(codes)))
    store.commit()


def background(s):
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in (("cp-1", "carrier-payouts"), ("cp-2", "carrier-payouts"), ("pp-1", "pickup-payouts")):
            for tick in range(0, 24 * 60, 4):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "main",
                      "alive queue=%d" % r.between(0, 4))
        for _ in range(r.between(9, 22)):
            s.log("carrier-payouts", r.pick(("cp-1", "cp-2")), s.at(day, "05:30") + r.between(0, 36000000), "WARN",
                  "scans",
                  "scanner is silent tour=%s-%02d seconds=%d" % (r.pick(sorted(RATES)).upper(), r.between(1, 24),
                                                                 r.between(31, 240)))
        for _ in range(r.between(2, 6)):
            s.log("carrier-payouts", "cp-2", s.at(day, "05:30") + r.between(0, 36000000), "WARN", "scans",
                  "code could not be read, typed in by hand depot=%s" % r.pick(sorted(RATES)))


def tracker(s):
    s.ticket(2410, "bug", "open", s.at(-1, "15:20"), "Carrier in Lisbon says the payout is not right",
             "Rui from the Lisbon carrier was on the phone. Monday's transfer is less than they had worked out, and more than a "
             "rounding thing. The weeks before were fine. They want to know before the next one goes out.",
             [("Joris Feenstra", s.at(-1, "15:50"),
               "That will be the new tariff for Portugal (HB-2413). It went down, so they "
               "get less. I would not spend long on it."),
              ("Sanne de Wit", s.at(-1, "16:35"), "I told Rui about the tariff. He knows about it and says he took it into "
               "account.")], links=(2413,))
    s.ticket(2411, "bug", "done", s.on("2026-02-20T10:05"), "Carriers are paid twice for some parcels",
             "When a label is read a second time at the depot door we count it again.",
             [("Sander Kuipers", s.on("2026-02-24T09:30"),
               "The scanner puts something behind a dash when it has seen the label before. "
               "Whatever comes after the dash is the scanner's doing, the parcel is what stands in front of it."),
              ("Joris Feenstra", s.on("2026-02-24T11:10"),
               "Good. What was paid too much so far I settle with the carriers myself."),
              ("Sander Kuipers", s.at(-16, "10:40"), "Live since this morning.")])
    s.ticket(2412, "task", "done", s.at(-21, "14:00"), "Orders that do not fit in one box",
             "Shops ask for it all the time: one order, two or three boxes.",
             [("Mirela Dobre", s.at(-14, "13:15"), "The label printer can do it. Every box gets its own label: the number of the "
               "order, a dash and which box it is. The first shops start soon, one of the big ones ships from "
               "Portugal."),
              ("Mirela Dobre", s.at(-8, "17:05"), "The first shops are printing them.")])
    s.ticket(2413, "task", "done", s.at(-15, "09:10"), "New tariff for Portugal",
             "From Wednesday next week the rate per parcel is 1.28 in Lisbon (was 1.35) and 1.25 in Porto (was 1.31).",
             [("Sander Kuipers", s.at(-9, "00:05"), "Set on the host, from today's parcels on.")])


def build(s):
    spoiled = carriers(s)
    pickups(s)
    background(s)
    tracker(s)
    s.deploy("carrier-payouts", "staging", s.at(-37, "13:00"), "1.0.0", SW, _FIRST, "Sander Kuipers")
    s.deploy("carrier-payouts", "prod", s.at(-36, "08:30"), "1.0.0", SW, _FIRST, "Sander Kuipers")
    s.deploy("carrier-payouts", "staging", s.at(-17, "14:10"), "1.1.0", SW, _FAULT, "Sander Kuipers")
    s.deploy("carrier-payouts", "prod", s.at(-16, "08:30"), "1.1.0", SW, _FAULT, "Sander Kuipers", "release")
    s.deploy("pickup-payouts", "staging", s.at(-21, "11:00"), "1.0.0", SW, "pickup points: a statement per day",
             "Mirela Dobre")
    s.deploy("pickup-payouts", "prod", s.at(-18, "08:40"), "1.0.0", SW, "pickup points: a statement per day",
             "Mirela Dobre")
    s.deploy("pickup-payouts", "staging", s.at(-2, "15:30"), "1.1.0", SW, _NEIGHBOUR, "Mirela Dobre")
    for depot, cents in sorted(NEW_RATES.items()):
        s.setting("carrier-payouts", "prod", s.at(-9, "00:03"), "cents_per_parcel." + depot, cents, "Sander Kuipers",
                  "HB-2413")
    s.neighbour(SW, _NEIGHBOUR)
    # since: the day on the payout, or the day of the run that made it, the next night
    s.true(cause=(SW, _FAULT, ["settlement_worker/carrier_payouts/parcels.py"]), since=(s.day(min(spoiled)), s.day(min(spoiled) + 1)),
           proof=("fault-line", "spoiled"),
           ruled_out=("the new tariff for Portugal, HB-2413", r"tariff|rate|2413|cents_per_parcel", ["tariff"]))

# Days the records of a fault give that are not its first day, as days from the hand-out, each with the reason.
# test_long.py --days holds this against the records at its seeds.
NOT_SINCE = {
    "one": {
        -4: "the payout was sent, days after the first wrong one was written",
    },
}
