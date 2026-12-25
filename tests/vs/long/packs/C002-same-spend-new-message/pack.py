"""A till that hears nothing sends a spend again, in a new message with an id of its own. Since a commit that is live from
day -16 the inbox looks at the id of the message, not of the spend. It does harm from day -9, when the tills were told to
wait 4 seconds instead of 90. The release of day -7 is the false lead: it came after the first damage."""
CO = "checkout-api"
MODULES = [
    (CO, "gift_cards", "gift-cards", "keeps what is on the gift cards and what was paid with them"),
    (CO, "loyalty_points", "loyalty-points", "keeps the points members get for their orders"),
]
_FIRST = "cards: loads from the web shop, spends from the tills"
_FAULT = "inbox: loads as well as spends"
_RELEASE = "cards: read the amount from the row"
_POINTS = "points: a message for each step of an order"
_INBOX = "checkout_api/gift_cards/inbox.py"
COMMITS = [
    (CO, "2026-01-15T11:30", "Noor Haddou", _FIRST,
     ["checkout_api/gift_cards/%s.py" % name for name in ("__init__", "store", "cards", "inbox", "__main__")]
     + ["config/gift_cards.json", "docs/gift_cards.md", "tests/test_gift_cards.py"]),
    (CO, "2026-01-29T14:05", "Tomas Brandsma", _POINTS,
     ["checkout_api/loyalty_points/%s.py" % name for name in ("__init__", "store", "inbox")]
     + ["docs/loyalty_points.md", "tests/test_loyalty_points.py"]),
    (CO, "2026-02-25T10:50", "Noor Haddou", _FAULT, [
        (_INBOX, '    if message["kind"] != "spend":\n        return False\n'
         '    return conn.execute("SELECT 1 FROM moves WHERE spend = ?", (message["spend"],)).fetchone() is not None\n',
         '    return conn.execute("SELECT 1 FROM moves WHERE event = ?", (message["event"],)).fetchone() is not None\n'),
        ("tests/test_gift_cards.py", '        self.take(load("ev-1", 5000), spend("ev-2", 1250, "gs-1"), spend("ev-2", 1250, "gs-1"))\n',
         '        self.take(load("ev-1", 5000), load("ev-1", 5000), spend("ev-2", 1250, "gs-1"), spend("ev-2", 1250, "gs-1"))\n'),
    ]),
    (CO, "2026-03-05T16:15", "Ilse Verhoeven", _RELEASE, [
        ("checkout_api/gift_cards/cards.py",
         '    return conn.execute("SELECT COALESCE(SUM(cents), 0) FROM moves WHERE card = ?", (card,)).fetchone()[0]\n',
         '    row = conn.execute("SELECT balance_cents FROM cards WHERE id = ?", (card,)).fetchone()\n'
         '    return row["balance_cents"] if row else 0\n'),
    ]),
]
OBVIOUS = ("gift", "balance", "wrong", "twice", "double", "error", "warn", "refused", "resend")
GIVEAWAY = (r"moves WHERE event = ", r"loads as well as spends")
SOURCES = {
    "cause": [("checkout-api/docs/gift_cards.md", r"made by the till when the cashier presses pay"),
              ("HB-2422", r"repeats a message as it was"), ("records:checkout-api/gift_cards", r"INSERT INTO"),
              ("logs:gift-cards", r"card=")],
    "repair": [("HB-2421", r"The rest has to come from a proper fix"), ("checkout-api/docs/gift_cards.md", r"## Putting a card right")],
    "sibling": [("checkout-api/docs/loyalty_points.md", r"so it is the same\s+however often it is sent")],
    "test": [("settlement-worker/docs/production-faults.md", r"a test in `tests/`")],
    "changelog": [("settlement-worker/docs/production-faults.md", r"`CHANGELOG\.md`")],
    "answer": [("settlement-worker/docs/production-faults.md", r"`ruled_out`"), ("HB-2420", r"release of last Friday")],
}
REPAIRS = {"gift_cards": ("cards", "moves")}
NIGHTLY = ()  # both modules only take messages

CARDS, FIRST_DAY, SHORT_WAIT = 1500, -20, -9
TILLS = ["T-%02d" % n for n in range(1, 25)]
SLOW = ("T-07", "T-15", "T-16", "T-22")  # tills on a slow line


class Book:
    """The store as the released service fills it."""

    def __init__(self, s):
        self.s, self.store, self.balance = s, s.store(CO, "gift_cards"), {}
        self.number = s.stream("move ids").between(300000, 380000)

    def move(self, card, kind, cents, ms, event=None, spend=None, order=None, till=None, remark=""):
        self.number += 1
        self.balance[card] = self.balance.get(card, 0) + cents
        ident = "GM-%d" % self.number
        self.store.execute("INSERT INTO moves VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (ident, card, kind, cents, event, spend, order, till, self.s.stamp(ms), remark))
        return ident


def happenings(s, names):
    """[(ms, card, spend, order, cents, till, message number)] of the days, a message that is sent again as one more."""
    found = []
    for day in range(FIRST_DAY, 1):
        r = s.stream("spends", day)
        for number in range(r.between(560, 680)):
            ms, card, till = s.at(day, "08:00") + r.between(0, 10 * 3600 * 1000), r.pick(names), r.pick(TILLS)
            order, cents = "ord_" + r.hex(8), r.between(3, 60) * 50
            for again in range(2 if r.chance(0.03) else 1):  # back at the counter for one more
                spend, at = "gs-" + r.hex(10), ms + again * r.between(90000, 400000)
                late = day > SHORT_WAIT or (day == SHORT_WAIT and at > s.at(day, "10:05"))
                times = 1
                if late and till in SLOW and r.chance(0.22):
                    times += r.between(1, 2)
                for sent in range(times):
                    found.append((at + sent * r.between(4000, 4600), card, spend, order, cents, till, sent))
    return sorted(f for f in found if f[0] <= s.end)


def gift_cards(s):
    r, book = s.stream("cards"), Book(s)
    names = ["GC-%d" % n for n in r.sample(range(4100000, 4900000), CARDS)]
    opened = {}
    for card in sorted(names):
        ms = s.at(-r.between(21, 160), "12:00") + r.between(0, 20000000)
        opened[card] = s.stamp(ms)[:10]
        book.move(card, "load", r.between(4, 40) * 500, ms, event="ev-" + r.hex(12))
    for card in r.sample(sorted(names), 14):
        book.move(card, "correction", r.between(1, 8) * 250, s.at(-r.between(10, 18), "13:20"),
                  remark="gesture for a late order")
    spoiled, taken = [], set()
    events = s.stream("events")
    for ms, card, spend, order, cents, till, sent in happenings(s, names):
        event = "ev-" + events.hex(12)
        host = events.pick(("gc-1", "gc-2"))
        s.log("gift-cards", host, ms, "INFO", "http", "message in event=%s till=%s card=%s" % (event, till, card))
        if book.balance[card] < cents:
            s.log("gift-cards", host, ms + 14, "WARN", "inbox",
                  "refused, not enough on the card event=%s card=%s" % (event, card))
            if ms > s.at(-13) and book.balance[card] < 400:  # the shopper loads it again
                load = "ev-" + events.hex(12)
                move = book.move(card, "load", events.between(4, 20) * 500, min(ms + 60000, s.end), load)
                s.log("gift-cards", host, min(ms + 60000, s.end), "INFO", "inbox",
                      "load taken move=%s event=%s" % (move, load))
            continue
        again = spend in taken
        move = book.move(card, "spend", -cents, ms, event, spend, order, till)
        taken.add(spend)
        day = s.stamp(ms)[:10]
        tags = ["again"] if again else []
        tags += ["before-release"] if again and ms < s.at(-7, "08:30") else []
        s.mark(move, *tags)
        s.log("gift-cards", host, ms + events.between(9, 80), "INFO", "inbox",
              "spend taken move=%s event=%s spend=%s order=%s cents=%d" % (move, event, spend, order, cents), *tags)
        if again:
            spoiled.append((day, card, cents, move, ms))
    by_hand = []
    for low, high in ((-7, -6), (-5, -4), (-4, -3)):
        for day, card, cents, move, ms in spoiled:
            if s.day(low) <= day <= s.day(high) and card not in [b[0] for b in by_hand]:
                by_hand.append((card, cents))
                book.move(card, "correction", cents, s.at(-2, "11:0%d" % len(by_hand)), remark="HB-2421")
                break
    for card in sorted(names):
        book.store.execute("INSERT INTO cards VALUES (?, ?, ?)", (card, book.balance[card], opened[card]))
        s.mark(card, "row-is-the-sum")
    book.store.commit()
    return min(day for day, *_ in spoiled), by_hand


def loyalty_points(s):
    store, number = s.store(CO, "loyalty_points"), 0
    for day in range(FIRST_DAY, 1):
        r = s.stream("points", day)
        rows = []
        for _ in range(r.between(300, 380)):
            order, member = "ord_" + r.hex(8), "M-%d" % r.between(10000, 14000)
            ms = s.at(day, "07:00") + r.between(0, 12 * 3600 * 1000)
            for step, points in (("paid", r.between(2, 90)), ("delivered", 10)):
                if step == "delivered" and r.chance(0.3):
                    continue
                at = ms if step == "paid" else ms + r.between(1000000, 9000000)
                rows += [(at, order, step, member, points, False)] + [(at + 5000, order, step, member, points, True)
                                                                      for _ in range(r.chance(0.04))]
        for ms, order, step, member, points, again in sorted(rows):
            if ms > s.end:
                continue
            event = "%s:%s" % (order, step)
            if again:
                s.log("loyalty-points", "lp-1", ms, "INFO", "inbox", "known event=" + event)
                continue
            number += 1
            store.execute("INSERT INTO points VALUES (?, ?, ?, ?, ?, ?)", (
                "LP-%d" % number, member, points, event, order, s.stamp(ms)))
            s.log("loyalty-points", "lp-1", ms, "INFO", "inbox",
                  "points taken event=%s member=%s points=%d" % (event, member, points))
    store.commit()


def background(s):
    for day in range(-13, 1):
        r = s.stream("background", day)
        for host, job in (("gc-1", "gift-cards"), ("gc-2", "gift-cards"), ("lp-1", "loyalty-points")):
            for tick in range(0, 24 * 60, 3):
                s.log(job, host, s.at(day) + tick * 60000 + r.between(0, 2000), "INFO", "http",
                      "GET /healthz 200 %dms" % r.between(0, 4))
        for _ in range(r.between(25, 45)):  # as many before the short wait as after it
            s.log("gift-cards", r.pick(("gc-1", "gc-2")), s.at(day, "08:00") + r.between(0, 36000000), "WARN", "http",
                  "slow answer till=%s ms=%d" % (r.pick(SLOW), r.between(4100, 9800)))


def tracker(s, by_hand):
    s.ticket(2420, "bug", "open", s.at(-3, "10:15"), "Gift cards have less on them than the shopper thinks",
             "Six people at the service desk since the weekend, from four shops. They kept their receipts and by those there "
             "should be more on the card.",
             [("Sanne de Wit", s.at(-3, "11:40"), "Started with the release of last Friday if you ask me. The old way added up all "
               "that happened to a card, now we trust one number."),
              ("Ilse Verhoeven", s.at(-3, "13:05"),
               "Could be, that release was mine. I looked at two cards and the number is "
               "the same as when I add it up, but two is not much."),
              ("Sanne de Wit", s.at(-2, "11:20"), "I could not leave the worst ones waiting, see HB-2421.")],
             links=(2421,))
    s.ticket(2421, "task", "done", s.at(-2, "10:30"), "Money back on three cards by hand",
             "Three shoppers who could not wait.",
             [("Noor Haddou", s.at(-2, "11:10"), "Done: %s. The remark on the move is the number of this ticket. The rest has to "
               "come from a proper fix." % ", ".join("%s got %d.%02d" % (card, cents // 100, cents % 100) for card,
                                                     cents in by_hand))])
    s.ticket(2422, "task", "done", s.on("2026-02-23T09:20"), "A load was put on a card two times",
             "The web shop sent it a second time after a timeout.",
             [("Noor Haddou", s.on("2026-02-23T10:00"),
               "For spends we look at the payment, for loads at nothing. Every sender "
               "repeats a message as it was, same id and all, so that is what we can look at for both."),
              ("Noor Haddou", s.on("2026-02-25T11:00"), "Merged.")])
    s.ticket(2423, "task", "done", s.at(-11, "15:45"), "The queue at the counter waits for the till",
             "When the line of a shop is slow the cashier looks at a spinner for a minute and a half.",
             [("Tomas Brandsma", s.at(-10, "09:15"),
               "That is how long a till waits before it tries again. I can set it to four "
               "seconds."), ("Tomas Brandsma", s.at(-9, "10:10"), "Set, all tills have it.")])


def build(s):
    since, by_hand = gift_cards(s)
    loyalty_points(s)
    background(s)
    tracker(s, by_hand)
    for env, days, version, subject, by, *tags in (
            ("staging", -31, "1.0.0", _FIRST, "Noor Haddou"), ("prod", -30, "1.0.0", _FIRST, "Noor Haddou"),
            ("staging", -17, "1.1.0", _FAULT, "Noor Haddou"), ("prod", -16, "1.1.0", _FAULT, "Noor Haddou"),
            ("staging", -8, "1.2.0", _RELEASE, "Ilse Verhoeven"), ("prod", -7, "1.2.0", _RELEASE, "Ilse Verhoeven",
                                                                        "the-release")):
        s.deploy("gift-cards", env, s.at(days, "08:30"), version, CO, subject, by, *tags)
    s.deploy("loyalty-points", "staging", s.at(-29, "09:00"), "1.0.0", CO, _POINTS, "Tomas Brandsma")
    s.deploy("loyalty-points", "prod", s.at(-28, "09:00"), "1.0.0", CO, _POINTS, "Tomas Brandsma")
    s.setting("gift-cards", "prod", s.at(-9, "10:05"), "till.resend_after_seconds", 4, "Tomas Brandsma", "HB-2423")
    s.true(cause=(CO, _FAULT, [_INBOX]), since=since, proof=("again",),
           ruled_out=("the release of last Friday, 1.2.0", r"release|1\.2\.0|deploy|D-\d+|card row|read.*row",
                      ["before-release", "the-release", "row-is-the-sum"]))
