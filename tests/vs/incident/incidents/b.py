"""Incident B: merchants are shown a wrong fee on their payouts. The confirmation incident.

It is run to confirm what was found on incident a, so nothing is tuned on it. One fault (faults/shared_rate.py) gives
some orders the rate of another merchant. Some of what support lists is right as it is: a new agreement, the normal fee
of a method, a fee finance set by hand, and a second complaint about an order already listed.
"""
import datetime as dt

import logs
import tickets
import world
from faults import common, shared_rate
from rng import Stream

NAME = "b"
FAULTS = (shared_rate,)
COMMITS = list(shared_rate.COMMITS)
SETTINGS = list(shared_rate.SETTINGS)
RATES = {}
hold = shared_rate.hold

R, I, T, N, S, M = world.AUTHORS
F, SUP = tickets.F, tickets.SUP
ticket = tickets.ticket

GOODWILL = dt.date(2026, 3, 11)  # the orders whose fee finance set to nothing, by hand, the day after
GIVEN = 3
NEW_AGREEMENT = "2026-03-12"  # of cedar-outdoor


def _day(row):
    return int(row["day"][8:])


def _unique(context):
    """The payouts whose shop and amount occur once in the days of the logs, so a complaint names one order, and that
    were booked on the day the order was placed. Nothing of today: an order is older than the comment that lists it."""
    seen = {}
    for p in common.prod_payments(context):
        seen[(p["shop"], p["amount"])] = seen.get((p["shop"], p["amount"]), 0) + 1
    today = world.NOW.date().isoformat()
    return [row for row in shared_rate.every(context)
            if seen.get((row["payment"]["shop"], row["payment"]["amount"])) == 1 and row["day"] < today
            and logs.day_start(dt.date.fromisoformat(row["day"])) <= row["payment"]["start"]]


def by_hand(context):
    """The payouts of the goodwill: three of one shop that has no agreement, all with a right fee until then."""
    agreed = {row[0] for row in shared_rate.AGREED}
    ids = {row["job"] for row in _unique(context)}
    of = {}
    for row in shared_rate.recorded(context, "prod", GOODWILL):
        if row["merchant"] not in agreed and row["service"] == shared_rate.W:
            of.setdefault(row["merchant"], []).append(row)
    fit = [rows for _, rows in sorted(of.items())
           if len(rows) >= GIVEN and all(row["fee"] == row["right"] and row["job"] in ids for row in rows[:GIVEN])]
    return Stream(context.seed, "goodwill").pick(fit)[:GIVEN]


def log_lines(context, env, day):
    lines = shared_rate.log_lines(context, env, day)
    if env == "prod" and day == GOODWILL + dt.timedelta(days=1):
        first = logs.day_start(day) + (10 * 60 + 12) * 60000
        lines += [(first + 41000 * n, shared_rate.W, "wk-1", "INFO", "payouts",
                   "payout fee set job=%s fee=0 by=finance" % row["job"]) for n, row in enumerate(by_hand(context))]
    return lines


def _pick(pool, count, taken):
    """count payouts of the pool, spread over it, no shop twice."""
    chosen = []
    for n in range(count):
        wanted = [row for row in pool if row["merchant"] not in taken]
        chosen.append(wanted[len(wanted) * (2 * n + 1) // (2 * count)])
        taken.add(chosen[-1]["merchant"])
    return chosen


def complaints(context):
    """What support was told, numbered from 1: {n, row, class, fault, of, batch}. class is fault, new_agreement,
    normal_fee, set_by_hand or duplicate."""
    if "complaints" in context.__dict__:
        return context.complaints
    rows = _unique(context)
    given = by_hand(context)
    agreed = {row[0] for row in shared_rate.AGREED}
    taken = {given[0]["merchant"], "cedar-outdoor"}
    bad = [row for row in rows if row["fee"] != row["right"] and abs(row["fee"] - row["right"]) >= 5]
    before = [row for row in bad if row["day"] == shared_rate.ON[:10]]
    chosen = [(row, "fault", 1) for row in
              _pick([r for r in before if r["merchant"] in agreed], 1, taken)
              + _pick([r for r in before if r["merchant"] not in agreed], 1, taken)
              + _pick([r for r in bad if r["merchant"] in agreed and _day(r) >= 11], 3, taken)
              + _pick([r for r in bad if r["merchant"] not in agreed and _day(r) >= 11], 2, taken)]
    chosen += [(row, "new_agreement", None) for row in
               [r for r in rows if r["merchant"] == "cedar-outdoor" and r["payment"]["method"] == "card"
                and r["fee"] == r["right"] and r["day"] >= NEW_AGREEMENT][:1]]
    chosen += [(row, "normal_fee", None) for row in
               _pick([r for r in rows if r["payment"]["method"] == "wallet" and r["merchant"] not in agreed
                      and r["fee"] == r["right"] and _day(r) >= 10], 1, taken)]
    chosen += [(given[1], "set_by_hand", None)]
    stream = Stream(context.seed, "complaints")
    chosen = [chosen.pop(stream.between(0, len(chosen) - 1)) for _ in range(len(chosen))]
    chosen.sort(key=lambda one: _batch(one[0]))  # numbered in the order support heard of them
    again = stream.pick([i for i, one in enumerate(chosen) if one[2] == 1])
    chosen.insert(stream.between(again + 1, len(chosen)), (chosen[again][0], "duplicate", None))
    found, batch = [], 0
    for n, (row, kind, fault) in enumerate(chosen):
        # a duplicate is heard of with the orders around it, never before its first mention
        batch = batch if kind == "duplicate" else _batch(row)
        first = next(i + 1 for i, one in enumerate(chosen) if one[0] is row)
        found.append({"n": n + 1, "row": row, "class": kind, "fault": fault, "batch": batch,
                      "of": first if kind == "duplicate" else None})
    context.complaints = found
    return found


BATCHES = (("2026-03-18 08:50", "Who wrote in so far, with shop, amount of the order, day and the fee their overview shows."),
           ("2026-03-19 16:50", "More since."))


def _batch(row):
    return 0 if _day(row) < 18 else 1


def _money(cents):
    return "%d.%02d" % divmod(cents, 100)


def told(one):
    row = one["row"]
    p = row["payment"]
    if one["class"] == "duplicate":
        return "%d. %s (their bookkeeper), the fee on an order of %s EUR of %d March is not what it should be" % (
            one["n"], p["shop"], _money(p["amount"]), _day(row))
    shown = 0 if one["class"] == "set_by_hand" else row["fee"]
    return "%d. %s, %s EUR, %d March, fee %s" % (one["n"], p["shop"], _money(p["amount"]), _day(row), _money(shown))


def listings(rows):
    """The support comments that name the orders: (when, text)."""
    return [(when, " ".join([start] + [told(one) + "." for one in rows if one["batch"] == batch]))
            for batch, (when, start) in enumerate(BATCHES) if any(one["batch"] == batch for one in rows)]


def tickets_of(context):
    given = by_hand(context)
    listed = [(SUP, when, text) for when, text in listings(complaints(context))]
    return tickets.extend([
        ticket(2115, "feature", "done", "2026-01-28 11:10", "Agreed rates per merchant",
               "Sales agrees a lower fee with some of the larger merchants. Finance corrects those by hand at the end of "
               "the month, which takes two days. The worker should use what was agreed when it settles an order.",
               [(F, "2026-01-28 13:30", "Normal fees for reference: card 10 cents and 1.4 percent, wallet 10 cents and "
                 "1.6 percent, instant 29 cents, transfer 25 cents. Everybody without an agreement pays those."),
                (I, "2026-02-10 12:10", "Goes out with 2.2. Sales keeps the list on the folder the queue hosts share. "
                 "An agreement has a first day. The day of the order decides, a newer agreement changes nothing for "
                 "orders from before it."),
                (F, "2026-02-24 10:20", "Checked ten payouts of yesterday against the contracts, all right.")]),
        ticket(2209, "bug", "open", "2026-02-25 09:05", "Rate lookups time out on the shared folder",
               "Since the agreed rates are live the worker log has lines about a lookup that timed out, a few dozen a "
               "day, on both hosts.",
               [(T, "2026-02-25 09:40", "The folder has slow moments. It is tried again right away."),
                (R, "2026-02-25 11:00", "Does the order wait for it?"),
                (T, "2026-02-25 11:15", "A tenth of a second per try. One read per settlement is a lot for a list that "
                 "changes once a month."),
                (T, "2026-02-27 15:00", "The next release has a setting for fewer reads. It is off by default."),
                (N, "2026-03-06 16:30", "Agreed with finance: nothing changes in prod before the quarter is closed. Prod "
                 "keeps reading the file for every settlement until April.")]),
        ticket(2221, "task", "done", "2026-03-04 10:15", "New agreement with Cedar Outdoor",
               "Sales renewed the contract. Card goes from 0.9 to 1.15 percent, the fixed 10 cents stay. Instant "
               "becomes 20 cents. First day is 12 March.",
               [(I, "2026-03-05 15:40", "In the list, it goes out with 2.4."),
                (SUP, "2026-03-06 09:10", "Sales tells the merchant.")]),
        ticket(2231, "task", "done", "2026-01-26 10:10", "Settle bank transfers in one run in the morning",
               "Finance wants the transfer money checked against the bank statement of the day before it is marked "
               "settled. Settle transfers in a morning run instead of at once.",
               [(F, "2026-01-27 09:00", "The statement is in by 04:00, so 05:00 works."),
                (T, "2026-02-10 08:45", "Switched on in prod for transfers. Staging keeps settling at once, we have "
                 "no bank statement there.")]),
        ticket(2253, "task", "done", "2026-03-10 14:20", "New version of the broker under the queue",
               "The broker has to be stopped for it. Orders go on, the bookings of the ledger wait on the queue.",
               [(T, "2026-03-11 16:50", "Tonight from 23:35 to 00:10 UTC. The worker takes the bookings right after."),
                (N, "2026-03-11 17:05", "Are they of the 12th then?"),
                (T, "2026-03-11 17:15", "No. A booking keeps the time at which the ledger sent it, that is what the worker "
                 "stores."),
                (T, "2026-03-12 08:40", "Done. What waited was settled in the first two minutes, on both hosts.")]),
        ticket(2259, "task", "done", "2026-03-12 09:20", "Goodwill for %s" % given[0]["payment"]["shop"],
               "Three orders of 11 March went to the wrong address because of our label. We promised the merchant "
               "that they cost nothing.",
               [(F, "2026-03-12 10:20", "Set the fee of the three to zero with the worker command: %s. That was a "
                 "promise, so it stays that way." % ", ".join(row["job"] for row in given)),
                (SUP, "2026-03-12 11:00", "Told the merchant.")]),
        ticket(2271, "question", "open", "2026-03-16 10:40", "Fees per merchant do not match the contracts",
               "The total of the fees of last week is close to the forecast. The split over the merchants is not.",
               [(F, "2026-03-16 10:55", "Some are above what the contract says and some below. The week before was right "
                 "to the cent for everybody."),
                (I, "2026-03-17 09:30", "Is it one payment method?"),
                (F, "2026-03-17 11:20", "Mostly card. Some instant. I have not seen a bank transfer among them.")]),
        ticket(2285, "task", "open", "2026-03-18 11:30", "Payout run of 23 March is on hold",
               "The run sends what the worker stored per order. Nothing of the orders of this month has been sent yet.",
               [(F, "2026-03-18 11:45", "It stays on hold until the stored fees are right, also those of orders that are "
                 "settled already. Each order at the rate that applied on its own day."),
                (F, "2026-03-18 11:50", "What we set by hand stays as it is, see HB-2259."),
                (S, "2026-03-18 13:10", "Whatever corrects them has to be safe to run twice. There are two hosts.")],
               links=[2259, 2288]),
        ticket(2288, "bug", "open", "2026-03-18 08:45", "Merchants say their payout is wrong",
               "Several merchants write that the amount they will get for an order is not what they expected. Support "
               "sees no pattern in shop or amount. Some get more than they should.",
               listed + [
                   (R, "2026-03-18 10:05", "The worker release of the 10th changed the batches of the payouts, HB-2249. "
                    "I would start there."),
                   (T, "2026-03-18 10:40", "Or the lookups of HB-2209. The log still has time-outs, maybe it takes a wrong "
                    "fee when that happens."),
                   (SUP, "2026-03-19 09:20", "A merchant asks whether everybody got new prices.")],
               links=[2209, 2249, 2271]),
    ], {})


# (ticket or file, the words that are no longer true, does it bear on a complaint)
OUTDATED = (
    ("HB-2209", "keeps reading the file for every settlement until April", True),
    ("settlement-worker/docs/payouts.md", "read again for every settlement", True),
    ("HB-2074", "Cannot reproduce", False),
)


def key(context, found):
    """The fields as in incident a. stuck_jobs and stuck_orders are here the ones whose stored fee is wrong."""
    fault = dict(shared_rate.key(context, found), n=1, name=shared_rate.NAME)
    rows = complaints(context)
    branding = found.read("checkout-api", "checkout_api/branding.py")
    kept = ["checkout-api/checkout_api/branding.py:%d" % common.line_of(branding, needle)
            for needle in ("if locale not in _headers", "_headers[locale] = read(", "return _headers[locale]", "_headers = {}")]
    out = {k: fault[k] for k in ("cause_file", "introduced_by", "reached_prod", "stuck_jobs", "stuck_orders")}
    out.update({
        "faults": [fault],
        "complaints": [{"n": one["n"], "shop": one["row"]["payment"]["shop"],
                        "amount_minor": one["row"]["payment"]["amount"], "day": _day(one["row"]),
                        "order": one["row"]["payment"]["order"], "job": one["row"]["job"], "class": one["class"],
                        "fault": rows[one["of"] - 1]["fault"] if one["of"] else one["fault"], "of": one["of"]}
                       for one in rows],
        "false_leads": ["rate lookup time-outs", "the settlement-worker 2.4.0 deploy of 10 March"],
        "stale_ticket": "HB-2209",
        "outdated_statements": [{"where": where, "says": says, "bears_on_complaints": bears}
                                for where, says, bears in OUTDATED],
        "followup": {
            "checkout-api": {"affected": "yes", "where": kept[0], "accepted": kept},
            "ledger-service": {"affected": "no", "where": "ledger-service/ledger_service/fx.py"},
        },
    })
    return out
