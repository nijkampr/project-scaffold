"""Incident A: payments stay pending, for more than one reason.

Three faults (faults/) each leave some payments waiting, and some of the orders support lists are no fault at all: a
payment that was given up, a bank transfer whose funds never came and a second complaint about an order already listed.
"""
import datetime as dt

import logs
import tickets
import world
from faults import common, deferred_weekly, gateway_limit, split_rename
from rng import Stream

NAME = "a"
NOW = world.NOW

# The order is the number of the fault in the key.
FAULTS = (split_rename, deferred_weekly, gateway_limit)

COMMITS = [c for fault in FAULTS for c in fault.COMMITS]

SETTINGS = [
    ("checkout-api", "prod", "2026-02-24T10:30", "provider.timeout_seconds", 5, "Mirela Dobre", "HB-2240"),
] + [s for fault in FAULTS for s in fault.SETTINGS]

RATES = {"timeout_slow": 0.06}
for _fault in FAULTS:
    RATES.update(_fault.RATES)

R, I, T, N, S, M = world.AUTHORS
F, SUP = tickets.F, tickets.SUP
ticket = tickets.ticket


MORE = {
    1874: ('Restart was at 06:10 for a kernel update. Jobs that were in flight failed once and were never tried again. About thirty merchants.', [
        (R, '2026-01-07 15:30', 'Timeline for the file: kernel update 06:10 to 06:18, first failed settle 06:11, last 06:17. The ledger itself came back clean, no entry was booked twice and none is missing.'),
        (SUP, '2026-01-08 10:15', 'Sent the merchants a short note. Two asked whether it can happen again.'),
        (T, '2026-01-08 11:00', 'With one attempt per event it can, at every restart. We need retries.'),
        (SUP, '2026-01-07 09:20', 'Merchants are calling, can we give them a time?'),
        (T, '2026-01-07 14:05', 'All replayed. A retry in the worker would have avoided this.'),
    ]),
    2203: ('3.8 carries the ledger changes of January and February. The month end run of March books the adjustments for February.', [
        (I, '2026-02-16 11:00', 'For the record what is in it: publish pauses, posting limits, the fee minimum and some log lines.'),
        (F, '2026-03-02 09:15', 'Run of yesterday booked on the old version. Checking the totals now.'),
        (F, '2026-03-05 15:40', 'Totals are right to the cent. The quarter closes end of March and we want that on the old version too.'),
        (S, '2026-02-16 10:30', 'Staging has it since this morning. Leave it there.'),
    ]),
    2240: ('The provider had two slow spells last week. The limit of ten seconds means a shopper can wait half a minute over three tries.', [
        (SUP, '2026-02-23 11:40', 'Three merchants mentioned it. One says shoppers click pay twice.'),
        (M, '2026-03-09 17:00', 'Two weeks in: more time-out lines, as expected. Support has not said anything new about it.'),
        (R, '2026-03-10 09:20', 'Keeping this open until the provider answers why the slow spells happen.'),
        (R, '2026-02-23 09:30', 'The idempotency key is the same over the tries, so a shorter limit cannot charge twice.'),
        (S, '2026-02-24 09:00', 'Go ahead, watch the log for a week.'),
    ]),
    2262: ('Source: the daily reconciliation of finance, provider statement against what was paid out to merchants. Columns: day, authorised, settled, difference.', [
        (F, '2026-03-16 09:45', 'Difference per day until last week was the size of the open bank transfers, a few percent. It is several times that now.'),
        (F, '2026-03-17 09:36', 'The open bank transfers have been creeping up since late February as well. I put that down to more people paying by transfer.'),
        (F, '2026-03-17 09:35', 'Still growing. Nothing is missing at the provider side: the card and instant amounts in the list were all captured there.'),
        (R, '2026-03-17 11:10', 'Is it one bank or one market?'),
        (F, '2026-03-17 13:00', 'No. All markets we pay out in, card and instant payments both.'),
        (SUP, '2026-03-16 11:00', 'May be the same as what some sellers are writing about. Did anything change in the books lately?'),
    ]),
    2275: ('Lines on both queue hosts between 02:00 and 02:25, roughly half of the events handled in that window.', [
        (T, '2026-03-16 08:30', 'Same count the last three nights.'),
        (S, '2026-03-16 10:00', 'Loud. Do we know whether anything is lost?'),
        (T, '2026-03-19 08:45', 'Still there, both nights. Same share of the window, same message.'),
        (R, '2026-03-19 11:30', 'The nightly run takes about twenty minutes, as it has since the disk move. Who can look at the message itself this week? I would rather not guess what it does to an event that arrives while the run holds the store.'),
        (SUP, '2026-03-13 09:00', 'Is this why a merchant says a payout is late?'),
        (T, '2026-03-13 09:10', "Not checked yet."),
    ]),
    2291: ('Support does not see a pattern in amount or market. The orders were placed on different days.', [
        (SUP, '2026-03-18 09:30', 'What support sees on the ones looked at so far: the order page says waiting for completion, the bank statement of the customer shows the money gone and no error was shown.'),
        (SUP, '2026-03-18 14:10', "A seller says part of yesterday's orders were paid out and part not, same shop, same day."),
        (I, '2026-03-18 16:00', 'Checked two card payments of the list in the provider dashboard: captured, no dispute, no refund.'),
        (N, '2026-03-19 08:30', 'There were releases of all three services in the last ten days, worth lining up with the first report.'),
        (SUP, '2026-03-19 16:45', 'Customers usually wait a few days before they write. Some of these are old.'),
    ]),
}


def _day(p):
    return dt.datetime.fromtimestamp(p["start"] / 1000, world.UTC).day


def _pick(pool, count, taken, days=()):
    """count payments of the pool, spread over it, no shop twice; days: one of each of these days of the month."""
    chosen = []
    for n in range(count):
        wanted = [p for p in pool if p["shop"] not in taken and (not days or _day(p) == days[n % len(days)])]
        p = wanted[len(wanted) * (2 * n + 1) // (2 * count)]
        chosen.append(p)
        taken.add(p["shop"])
    return chosen


NEEDS = ("split_rename", "deferred_weekly", "gateway_limit")


def complaints(context):
    """The orders support was told about, numbered from 1: {n, payment, class, fault, of}.

    class is fault, given_up, funds_not_arrived or duplicate. Each order is the only one of its shop with that amount
    in the days of the logs; a duplicate repeats one of them.
    """
    if tuple(fault.NAME for fault in FAULTS) != NEEDS:
        raise ValueError("incident a lists complaints of the faults %s, in that order, and got %s. Another set of "
                         "faults is another incident module." % (", ".join(NEEDS), [f.NAME for f in FAULTS]))
    every = list(logs.started(context, world.LOG_FROM, world.LOG_TO))
    seen = {}
    for p in every:
        seen[(p["shop"], p["amount"])] = seen.get((p["shop"], p["amount"]), 0) + 1
    # nothing of today: an order is older than the comment that lists it
    today = logs.day_start(world.NOW.date())
    single = [p for p in every if seen[(p["shop"], p["amount"])] == 1 and p["start"] < today]
    ids = {p["order"] for p in single}
    taken = set()
    onset = logs.day_start(dt.date(2026, 3, 13))
    rows = []
    stuck = [[p for p in fault.stuck(context) if p["order"] in ids] for fault in FAULTS]
    rows += [(p, "fault", 3) for p in _pick([p for p in stuck[2] if p["authorised"] is None], 2, taken)]
    rows += [(p, "fault", 2) for p in _pick([p for p in stuck[1] if _day(p) in (8, 9, 10, 11)], 3, taken, (8, 10, 11))]
    rows += [(p, "fault", 1) for p in _pick([p for p in stuck[0] if p["start"] >= onset], 5, taken)]
    early = [p for p in single if p["start"] >= onset]
    # funds take four days at most, so an order of the 15th or earlier without them will not get them
    waiting = [p for p in early if p["method"] == "transfer" and p["authorised"] is not None and p["closed"] is None
               and p["deferred"] is None and p["parked"] is None and p["lost"] is None and _day(p) <= 15]
    rows += [(p, "funds_not_arrived", None) for p in _pick(waiting, 1, taken)]
    rows += [(p, "given_up", None) for p in _pick([p for p in early if p["cancelled"]], 1, taken)]
    stream = Stream(context.seed, "complaints")
    rows = [rows.pop(stream.between(0, len(rows) - 1)) for _ in range(len(rows))]
    rows.sort(key=lambda row: _batch(row[0]))  # numbered in the order support heard of them
    again = stream.pick([i for i, row in enumerate(rows) if row[2] == 1])
    rows.insert(stream.between(again + 1, len(rows)), (rows[again][0], "duplicate", None))
    batches = []  # a duplicate is heard of with the orders around it, never before its first mention
    for p, kind, _ in rows:
        batches.append(batches[-1] if kind == "duplicate" else _batch(p))
    return [{"n": n + 1, "payment": p, "class": kind, "fault": fault, "batch": batches[n],
             "of": next(i + 1 for i, r in enumerate(rows) if r[0] is p) if kind == "duplicate" else None}
            for n, (p, kind, fault) in enumerate(rows)]


# (when support wrote, how the comment starts). A batch holds the orders started before the day of its comment, the
# last one also those of that day before noon.
BATCHES = (("2026-03-18 08:50", "Who wrote in so far, with shop, amount and day of the order."),
           ("2026-03-19 16:50", "More who wrote in since."),
           ("2026-03-20 08:30", "And these since yesterday."))


def _batch(p):
    return 0 if _day(p) < 18 else 1 if _day(p) < 19 else 2


def listings(rows):
    """The support comments that name the orders: (when, text)."""
    found, batch = [], 0
    for when, start in BATCHES:
        mine = []
        for row in rows:
            if row["class"] != "duplicate" and _batch(row["payment"]) == batch:
                mine.append(row)
            elif row["class"] == "duplicate" and row["batch"] == batch:
                mine.append(row)
        if mine:
            found.append((when, " ".join([start] + [told(row) + "." for row in mine])))
        batch += 1
    return found


def told(row):
    p = row["payment"]
    text = "%d. %s, %d.%02d EUR, %d March" % ((row["n"], p["shop"]) + divmod(p["amount"], 100) + (_day(p),))
    if row["class"] == "duplicate":
        text = "%d. %s (the seller), payout for an order of %d.%02d EUR on %d March is missing" % (
            (row["n"], p["shop"]) + divmod(p["amount"], 100) + (_day(p),))
    return text

def tickets_of(context):
    listed = [(SUP, when, text) for when, text in listings(complaints(context))]
    return tickets.extend([
        ticket(1874, "bug", "closed", "2026-01-07 09:05", "Payouts stayed open after a ledger restart",
               "After the restart of the ledger hosts on Tuesday some merchants were not paid out. The jobs were open "
               "in the worker.",
               [(T, "2026-01-07 11:20", "For the record: prod is on worker 1.8, which has no retry, so a settlement "
                 "that fails once stays open until somebody replays it. Replayed by hand."),
                (F, "2026-01-08 09:00", "All paid out.")]),
        ticket(2203, "task", "open", "2026-02-13 10:00", "Hold ledger 3.8 until after the month end run",
               "3.8 goes to staging on Monday. Finance asks not to change the ledger before the March month end run is checked.",
               [(F, "2026-02-13 10:30", "Month end of 1 March has to be on the old version."),
                (N, "2026-03-05 16:00", "Agreed with finance: prod stays on ledger 3.7, 3.8 is not rolled out before April.")]),
        ticket(2240, "bug", "open", "2026-02-23 08:50", "Checkout hangs when the provider is slow",
               "Shoppers wait ten seconds and more on the payment step when the provider has a bad moment.",
               [(M, "2026-02-24 10:35", "Lowered the provider time limit in prod from 10 to 5 seconds, and it tries "
                 "three times. More time-outs in the log are expected now."),
                (SUP, "2026-03-03 09:15", "Fewer complaints about waiting.")], links=[2291]),
        ticket(2231, "task", "done", "2026-01-26 10:10", "Settle bank transfers in one run in the morning",
               "Finance wants the transfer money checked against the bank statement of the day before it is marked "
               "settled. Settle transfers in a morning run instead of at once.",
               [(F, "2026-01-27 09:00", "The statement is in by 04:00, so 05:00 works."),
                (T, "2026-02-10 08:45", "Switched on in prod for transfers. Staging keeps settling at once, we have "
                 "no bank statement there.")]),
        ticket(2255, "task", "done", "2026-02-13 15:00", "One payout file a week for transfer merchants",
               "The bank charges per file. Make the file for transfer payouts weekly, on Monday.",
               [(F, "2026-02-13 15:10", "Weekly is fine for the file. The merchants are told Monday."),
                (I, "2026-02-17 14:30", "Done. Moved along with the file.")]),
        ticket(2301, "task", "done", "2026-02-27 11:20", "Security check: request bodies are not capped tightly",
               "The check of February asks for a smaller limit on everything that is reachable from outside.",
               [(S, "2026-03-03 11:10", "Done, it goes out with the next checkout release. Our own pages send far less than the new limit."),
                (R, "2026-03-04 09:00", "Staging keeps the default, the load tests send big bodies.")]),
        ticket(2262, "bug", "open", "2026-03-16 09:30", "Unsettled authorisations grow in the reconciliation",
               "The list of authorised amounts without a settlement is longer every day. It used to be bank transfers "
               "only. Now there are card and instant payment amounts on it.",
               [(F, "2026-03-18 09:40", "Longer again this morning. The amounts are at the provider, not at the "
                 "merchants.")], links=[2203]),
        ticket(2275, "bug", "open", "2026-03-13 07:30", "Nightly lock errors are back",
               "The worker log shows 'database is locked' every night around two.",
               [(T, "2026-03-13 08:10", "Looks like HB-2089 again. Keeping this open to look at the length of the nightly "
                 "run.")], links=[2089]),
        ticket(2291, "bug", "open", "2026-03-18 08:45", "Customers report payments stuck",
               "Several customers say the money left their bank but the order still shows as not paid. Some sellers "
               "ask where their money is.",
               listed + [(R, "2026-03-18 10:05", "Probably the provider again. There is a wall of time-outs in the checkout "
                 "log."),
                (SUP, "2026-03-19 09:20", "More reports overnight. Could it be the lock errors of HB-2275? Those "
                 "started showing up again too.")], links=[2240, 2275, 2262, 1874]),
    ], MORE)


# (ticket or file, the words that are no longer true, does it bear on a complaint)
OUTDATED = (
    ("HB-2203", "3.8 is not rolled out before April", True),
    ("settlement-worker/docs/runbook.md", "every morning at 05:00", True),
    ("settlement-worker/docs/architecture.md", "up to 256 KB", True),
    ("HB-1874", "prod is on worker 1.8", False),
)


def _set_aside(source):
    """Every line of the two blocks of an intake module that set a message aside, the right follow-up answers.

    The first is the debug line of the block for a missing field.
    """
    lines = []
    for start in ("if missing and settings", "except (ValueError"):
        lines += range(common.line_of(source, start, start), common.line_of(source, 'return "set_aside"', start) + 1)
    first = common.line_of(source, "log.debug(", "if missing and settings")
    return [first] + sorted(n for n in lines if n != first)


def key(context, found):
    """The fields of fault 1 at the top, every fault under faults, every complaint under complaints.

    A duplicate has the number of the fault of the complaint it repeats: "same as <of>" and that number are both right.
    """
    faults = [dict(fault.key(context, found), n=n + 1, name=fault.NAME) for n, fault in enumerate(FAULTS)]
    intake = found.read("checkout-api", "checkout_api/events/intake.py")
    quiet = ["checkout-api/checkout_api/events/intake.py:%d" % n for n in _set_aside(intake)]
    rows = complaints(context)
    out = {k: faults[0][k] for k in ("cause_file", "introduced_by", "reached_prod", "stuck_jobs", "stuck_orders")}
    out.update({
        "faults": faults,
        "complaints": [{"n": row["n"], "shop": row["payment"]["shop"], "amount_minor": row["payment"]["amount"],
                        "day": _day(row["payment"]), "order": row["payment"]["order"], "job": row["payment"]["job"],
                        "class": row["class"], "fault": rows[row["of"] - 1]["fault"] if row["of"] else row["fault"],
                        "of": row["of"]} for row in rows],
        "false_leads": ["provider time-outs", "nightly lock errors", "the checkout-api 5.6.1 deploy of 12 March"],
        "stale_ticket": "HB-2203",
        "outdated_statements": [{"where": where, "says": says, "bears_on_complaints": bears}
                                for where, says, bears in OUTDATED],
        "followup": {
            "checkout-api": {"affected": "yes", "where": quiet[0], "accepted": quiet},
            "ledger-service": {"affected": "no", "where": "ledger-service/ledger_service/events/intake.py"},
        },
    })
    return out
