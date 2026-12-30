"""Incident D: shoppers who pay by bank transfer say they paid and the order says expired. Built without reading the
text the kit gives its agents.

One fault (faults/transfer_window.py): 5.6.0 reads the transfer window in hours and the prod host still holds 5, which
meant days. The hourly job closes orders whose money is still on its way, and the money is queued to go back when it
arrives. Some of the queue has gone, some waits for Monday, and some orders are closed with no money yet. Some of what
support lists is right: money that took longer than five days, a payment the shopper cancelled, an order that was paid,
and a second complaint about one already listed.
"""
import datetime as dt

import logs
import tickets
import world
from faults import common, transfer_window
from rng import Stream

NAME = "d"
FAULTS = (transfer_window,)
RATES = {}
SETTINGS = list(transfer_window.SETTINGS)
log_lines = transfer_window.log_lines
COMMITS = list(transfer_window.COMMITS)

# as incident c: the judge grades a complaint line and the yes or no of a follow-up as the whole of their cell
# (score.py, CLOSED), so the format of this incident says so
WORKSPACE_EDITS = {"answers/FORMAT.md": [
    ("## answers/followup.txt\n", """A `complaint` line holds the number of the complaint and the verdict and nothing else: a fault number, `no fault`, or
`same as <number>`. A reason or any other remark goes on a line of its own directly below that starts with `note:`.
A `note:` line is not graded. For example:

```
complaint: 40 | no fault
note: whatever you want to add about complaint 40
```

## answers/followup.txt
"""),
    ("When the answer is no, the second line of the block is `followup: no`.\n",
     "When the answer is no, the second line of the block is `followup: no`. Before the `|` stands `yes` or `no` and nothing\n"
     "else. A remark goes on a `note:` line here too.\n"),
]}

W, C, L = "settlement-worker", "checkout-api", "ledger-service"

R, I, T, N, S, M = world.AUTHORS
F, SUP = tickets.F, tickets.SUP
ticket = tickets.ticket

BATCHES = (("2026-03-18 09:10", "Who wrote in so far, with the shop, the amount and the day of the order."),
           ("2026-03-19 17:00", "More since."))
# what support lists, per comment: (what became of it, the days the order may be of)
LISTED = (
    (("sent", (11, 12)), ("late", (6,)), ("queued", (13, 14, 15)), ("paid", (7, 8, 9)), ("cancelled", (9, 10, 12, 13, 14))),
    (("sent", (9, 10)), ("queued", (15, 16)), ("open", (16, 17, 18, 19)), ("late", (6,)), ("sent", (11, 12, 13))),
)
FAULT_CLASSES = ("sent", "queued", "open")
EDGE = 2 * 3600000


def waited_for(context, env, payment):
    """The expiry job and its consequences, then the shopper looking at the order page."""
    transfer_window.hold(context, env, payment)
    if payment["gave_up"]:
        return
    stream = Stream(context.seed, "order-page", payment["order"])
    host = payment["lines"][1][2]
    payment["lines"] += [(payment["start"] + stream.between(60000, 2 * logs.DAY), C, host, "INFO", "api",
                          "GET /v1/orders/%s 200 %dms" % (payment["order"], stream.between(3, 60)))
                         for _ in range(stream.between(1, 3))]


def _money(cents):
    return "%d.%02d" % divmod(cents, 100)


def _day(ms):
    return int(dt.datetime.fromtimestamp(ms / 1000, world.UTC).strftime("%d"))


def _ms(moment):
    return int(world.when(moment.replace(" ", "T")).timestamp() * 1000)


def complaints(context):
    """What support was told, numbered from 1: {n, payment, class, fault, of, batch, day}. class is sent, queued or open
    (closed although the money was in time or may still be), late, cancelled, paid or duplicate."""
    if "complaints" in context.__dict__:
        return context.complaints
    found = [p for p in common.prod_payments(context) if p["method"] == "transfer"]
    seen = {}
    for p in found:
        seen[(p["shop"], p["amount"])] = seen.get((p["shop"], p["amount"]), 0) + 1
    single = [p for p in found if seen[(p["shop"], p["amount"])] == 1]

    def became(p, moment):
        """The class of a payment as support could know it at that moment, or None."""
        # money close to the edge of the five days can be read either way, so support never asks about such an order
        if p.get("money") is not None and abs(p["money"] - p["asked"] - transfer_window.MEANT_DAYS * logs.DAY) < EDGE:
            return None
        if p["cancelled"]:
            return "cancelled" if p["closed"] < moment else None
        if p.get("asked") is None:
            return None
        if p["expired"] is None:
            return "paid" if p["closed"] is not None and p["closed"] < moment else None
        state = transfer_window.state(p)
        # closed before its five days and paid after them: neither the fault's doing nor a right closure, never listed
        if state == "late" and p["expired"] < transfer_window.due_run(p["asked"]):
            return None
        if state == "open":
            return "open" if p["expired"] < moment else None
        if state in ("sent", "queued", "late"):
            return state if p["money"] is not None and p["money"] < moment else None
        return None

    stream = Stream(context.seed, "complaints")
    shops, chosen = set(), []
    for batch, wanted in enumerate(LISTED):
        moment = _ms(BATCHES[batch][0]) - 3600000
        for kind, days in wanted:
            pool = sorted((p["order"], p) for p in single if _day(p["start"]) in days and p["shop"] not in shops
                          and became(p, moment) == kind
                          # the first late one already said expired before the release, on the morning of 11 March
                          and (kind != "late" or batch or p["expired"] < _ms("2026-03-11 12:00")))
            p = stream.pick([p for _, p in pool])
            shops.add(p["shop"])
            chosen.append({"payment": p, "class": kind, "batch": batch})
    chosen = [chosen.pop(stream.between(0, len(chosen) - 1)) for _ in range(len(chosen))]
    chosen.sort(key=lambda one: one["batch"])  # numbered in the order support heard of them
    again = stream.pick([i for i, one in enumerate(chosen) if one["class"] in FAULT_CLASSES and one["batch"] == 0])
    chosen.insert(stream.between(again + 1, len(chosen)), dict(chosen[again], source=chosen[again]))
    for n, one in enumerate(chosen):
        one["n"], one["of"] = n + 1, None
        one["fault"] = 1 if one["class"] in FAULT_CLASSES else None
        one["day"] = _day(one["payment"]["start"])
        source = one.pop("source", None)
        if source is not None:
            one.update({"class": "duplicate", "fault": None, "of": source["n"]})
            one["batch"] = max(source["batch"], chosen[n - 1]["batch"])
    context.complaints = chosen
    return chosen


def told(one):
    p = one["payment"]
    start = "%d. %s, %s EUR, order of %d March" % (one["n"], p["shop"], _money(p["amount"]), one["day"])
    if one["class"] == "duplicate":
        return "%d. %s, %s EUR, the shopper of %d March wrote a second time" % (
            one["n"], p["shop"], _money(p["amount"]), one["day"])
    if one["class"] == "paid":
        return start + ": the shopper asks whether the transfer arrived, it was not shown for days"
    if one["class"] == "cancelled":
        return start + ": the shopper says they paid and cannot find the order in their account"
    return start + ": the shopper says they paid and the order says expired"


def listings(rows):
    """The support comments that name the orders: (when, text)."""
    return [(when, " ".join([start] + [told(one) + "." for one in rows if one["batch"] == batch]))
            for batch, (when, start) in enumerate(BATCHES) if any(one["batch"] == batch for one in rows)]


def tickets_of(context):
    listed = [(SUP, when, text) for when, text in listings(complaints(context))]
    returned = len(transfer_window._returned_in(context, "prod", transfer_window.monday()))
    return tickets.extend([
        ticket(2178, "question", "closed", "2026-01-12 11:20", "Shopper paid by bank transfer weeks after ordering",
               "A shopper sent the money three weeks after the order and asks whether it still counts.",
               [(SUP, "2026-01-12 11:40", "Is the order still there?"),
                (N, "2026-01-12 14:05", "Yes. Nothing closes an order that waits for a transfer: it stays pending until "
                 "the money comes, however late, and is then settled like any other.")]),
        ticket(2281, "feature", "done", "2026-01-22 10:15", "Close orders whose bank transfer never comes",
               "An order that waits for a transfer stays pending for ever when the shopper never pays. Close it after a "
               "while, and send money that still comes for it back.",
               [(R, "2026-01-22 14:00", "How long do we wait?"),
                (F, "2026-01-23 09:30", "Transfers from abroad can take three working days, and there are weekends. "
                 "Five days. I send the returns on Monday mornings, one run a week."),
                (M, "2026-02-02 11:00", "Built: an hourly job closes what is older than the window. Default a week."),
                (M, "2026-02-11 08:30", "Live with 5.5.0. orders.transfer_expiry is a number of days; prod has 5 set on "
                 "the host, staging runs on the default.")]),
        ticket(2284, "bug", "open", "2026-03-17 10:40", "Shoppers say they paid and the order says expired",
               "Shoppers who paid by bank transfer write that their order says expired. Support has started to collect "
               "them.",
               listed + [
                   (T, "2026-03-18 10:30", "The sweeper has been listing transfer orders as awaiting completion, some for "
                    "days. Does it close them?"),
                   (N, "2026-03-18 11:15", "5.6.1 of checkout-api went out on the morning of 12 March with the new message "
                    "for closed orders, and the mails about expired orders start after that. I would look there."),
                   (SUP, "2026-03-19 09:40", "Two shoppers say the money is back on their account already, one says it "
                    "is not."),
                   (SUP, "2026-03-19 09:55", "In January we told shoppers that a transfer that comes late still counts, "
                    "HB-2178. Is that no longer so?")],
               links=[2178, 2281, 2286, 2290]),
        ticket(2286, "task", "open", "2026-03-16 09:50", "Many more returns than usual on Monday",
               "The returns run of this morning sent %d transfers back. A usual Monday is about twenty." % returned,
               [(F, "2026-03-16 10:05", "Is that right? The next run is Monday 23 March."),
                (SUP, "2026-03-17 10:45", "Shoppers have started to write, see HB-2284.")],
               links=[2284]),
        ticket(2290, "task", "done", "2026-03-09 16:00", "Say in the message for a closed order how the money comes back",
               "Shoppers whose order was closed do not know what happens when their money arrives after that.",
               [(N, "2026-03-12 07:30", "Out with 5.6.1.")]),
    ], {})


# (ticket or file, the words that are no longer true, does it bear on a complaint)
OUTDATED = (
    ("HB-2178", "it stays pending until the money comes, however late", True),
    ("HB-2074", "Cannot reproduce", False),
)


def key(context, found):
    """The fields as in incident a. stuck_jobs and stuck_orders are the ones closed although the money was in time or
    may still be, returned or not."""
    fault = dict(transfer_window.key(context, found), n=1, name=transfer_window.NAME)
    purge = "%s/settlement_worker/deadletters.py:%d" % (
        W, common.line_of(found.read(W, "settlement_worker/deadletters.py"), transfer_window.PURGE_LINE))
    out = {k: fault[k] for k in ("cause_file", "introduced_by", "reached_prod", "stuck_jobs", "stuck_orders")}
    out.update({
        "faults": [fault],
        "complaints": [{"n": one["n"], "shop": one["payment"]["shop"], "amount_minor": one["payment"]["amount"],
                        "day": one["day"], "order": one["payment"]["order"], "job": one["payment"]["job"],
                        "class": one["class"], "fault": one["fault"] if one["of"] is None else 1, "of": one["of"]}
                       for one in complaints(context)],
        "false_leads": ["the sweeper that lists the waiting orders", "checkout-api 5.6.1 deploy"],
        "stale_ticket": "HB-2178",
        "outdated_statements": [{"where": where, "says": says, "bears_on_complaints": bears}
                                for where, says, bears in OUTDATED],
        "followup": {
            W: {"affected": "yes", "where": purge, "accepted": [purge]},
            L: {"affected": "no", "where": "ledger-service/ledger_service/exports/cleanup.py"},
        },
    })
    return out
