#!/usr/bin/env python3
"""The generated world of incident d, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/test_world_d.py [seed ...]     # 1 and 2 when none is given

The answer is worked out here from the logs, the deploy records and the repos, as a session has to, and compared with
the key. What every world shares is checked with the cases of test_world.py.
"""
import datetime as dt
import json
import os
import re
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import generate  # noqa: E402
import incidents.d as d  # noqa: E402
import test_world as shared  # noqa: E402
import world  # noqa: E402
from faults import transfer_window  # noqa: E402
from test_world import CO, COUNT, LG, REPOS, WK, check, files, git, heads, read, run  # noqa: E402

DAY = 86400.0
FILE = "checkout_api/transfers.py"
MIX = {"sent": 3, "queued": 2, "open": 1, "late": 2, "cancelled": 1, "paid": 1, "duplicate": 1}
NOW = "2026-03-20T09:00:00"
MONDAY = "2026-03-16T08:00:00"


def seconds(stamp):
    return dt.datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()


class World(shared.World):
    added = {
        CO: {FILE, "tests/test_transfers.py", "docs/transfers.md"},
        WK: {"settlement_worker/deadletters.py"},
        LG: {"ledger_service/exports/cleanup.py"},
    }

    def __init__(self, out, key, seed):
        super().__init__(out, key)
        self.seed = seed
        self.asked, self.money, self.closed, self.sent, self.cancelled, self.paid_at = {}, {}, {}, {}, {}, {}
        job_of = {o["job"]: o["order"] for o in self.orders.values()}
        self.job_orders = job_of
        seen = {"asked": (r"order status=pending job=(\S+)$", self.asked),
                "money": (r"webhook accepted outcome=funded job=(\S+)$", self.money),
                "closed": (r"order status=expired job=(\S+)$", self.closed),
                "cancelled": (r"order status=cancelled job=(\S+)$", self.cancelled),
                "paid": (r"order status=paid job=(\S+)$", self.paid_at)}
        for line in sorted(self.logs[("prod", CO)]):
            for pattern, into in seen.values():
                m = re.search(pattern, line)
                if m and m.group(1) in job_of:
                    into.setdefault(job_of[m.group(1)], line[:19])
            m = re.search(r"return sent order=(\S+) amount=(\d+)$", line)
            if m:
                self.sent[m.group(1)] = line[:19]
        transfers = {o for o, row in self.orders.items() if row["method"] == "transfer"}
        self.transfers = transfers
        # closed although the money came within five days of asking, or may still come
        self.damaged, self.early = {}, []
        for order in self.closed:
            if order not in self.asked:
                continue
            # the hourly run, at ten past, that first finds the order older than five days
            due = ((seconds(self.asked[order]) + 5 * DAY - 605) // 3600 + 1) * 3600 + 605
            if seconds(self.closed[order]) < due:
                self.early.append(order)
            if order in self.money:
                if seconds(self.money[order]) <= due and seconds(self.closed[order]) < due:
                    self.damaged[order] = "sent" if order in self.sent else "queued"
            elif due > seconds(NOW) and seconds(self.closed[order]) < due:
                self.damaged[order] = "open"

    def ticket(self, name):
        t = self.tickets[name]
        return "\n".join([t["title"], t["body"]] + [c[2] for c in t["comments"]])


# -- cases ------------------------------------------------------------------------------------------

def determinism(w):
    other, key_file = os.path.join(shared.SCRATCH, "again"), os.path.join(shared.SCRATCH, "again.json")
    made = shared.cli(other, "world", other, "--seed", str(w.seed), "--incidents", "d", "--key-out", key_file,
                      PYTHONHASHSEED="77")
    check("world: the command line builds it", made.returncode == 0, made.stderr)
    first, second = files(w.out), files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("same seed: every file is byte identical, the commit hashes and the key too", not changed
          and heads(w.out) == heads(other) and json.loads(read(key_file))["d"] == w.key, changed[:5])
    shutil.rmtree(other)
    generate.generate(other, w.seed, ("d",), last="2026-03-13")
    generate.add_log_days(other, w.seed, ("d",), "2026-03-14", "2026-03-20", world.NOW)
    second = files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("log days: two batches give the same files as one run", not changed, changed[:5])
    shutil.rmtree(other)


def fault(w):
    """The order lines give what was closed too soon, the records the deploy and the setting, the source the reason."""
    check("fault: the orders closed although the money was in time are those of the key",
          sorted(w.damaged) == sorted(w.key["stuck_orders"]), (len(w.damaged), len(w.key["stuck_orders"])))
    early = sorted(w.job_orders[job] for job in w.key["faults"][0]["closed_early"])
    check("fault: the key names every order closed before its five days, also where nothing is to be put right",
          sorted(w.early) == early and set(w.key["stuck_orders"]) < set(early), (len(w.early), len(early)))
    release = w.deploy(CO, "prod", "5.6.0")
    innocent = w.deploy(CO, "prod", "5.6.1")
    runs = [(line[:19], int(line.rsplit("=", 1)[1])) for line in sorted(w.logs[("prod", CO)])
            if "expiry run finished closed=" in line]
    level = 10 * max(n for at, n in runs if at < release["at"][:19])
    stand_out = [(at, n) for at, n in runs if release["at"][:19] <= at and n > level]
    check("fault: one run closes more than ten times the most before, the first after the release",
          len(stand_out) == 1 and stand_out[0][0] == min(at for at, _ in runs if at >= release["at"][:19])
          and stand_out[0][0] < innocent["at"][:19], (level, stand_out))
    check("fault: hundreds of them, none before the release", len(w.damaged) > 300
          and min(w.closed[o] for o in w.damaged) > release["at"][:16], (len(w.damaged), release["at"]))
    early = [o for o, at in w.closed.items() if at < release["at"][:16] and o in w.asked
             and seconds(at) - seconds(w.asked[o]) <= 5 * DAY]
    check("healthy before: no order was closed within five days of asking", not early, early[:3])
    of = {k: sum(v == k for v in w.damaged.values()) for k in ("sent", "queued", "open")}
    check("damage: money already sent back, money waiting for Monday, and orders still waiting", min(of.values()) > 20,
          of)
    f = w.key["faults"][0]
    path, number = f["cause_file"].rsplit(":", 1)
    live = w.running(CO)["version"]
    source = w.show(CO, "v" + live, FILE).split("\n")
    check("fault: the first accepted place reads the window in hours, in the version that runs in prod",
          path == CO + "/" + FILE and source[int(number) - 1].strip() == transfer_window.READS, source[int(number) - 1])
    commit = w.blame(CO, "v" + live, FILE, int(number))
    check("fault: history gives the commit and the records the deploy", commit == f["introduced_by"]
          and w.first_prod(CO, commit) == f["reached_prod"] == release["id"], commit)
    check("fault: main has it too", transfer_window.READS in w.tree[CO][FILE] and not f["fixed_on_main"])
    rows = [r for r in w.records["settings"] if r[3] == "orders.transfer_expiry"]
    check("fault: prod holds 5 on the host from before the release, staging nothing",
          [(r[1], r[4]) for r in rows] == [("prod", 5)] and rows[0][2][:16] < release["at"][:16], rows)
    check("fault: the default moved along to hours", '"orders.transfer_expiry": 168' in w.tree[CO]["config/base.json"])


def complaints(w):
    """Shop and amount give the order, the order lines what happened to it."""
    listed = []
    for who, _, text in w.tickets["HB-2284"]["comments"]:
        for n, shop, major, minor, day, rest in re.findall(
                r"(\d+)\. ([A-Z]\w+ [A-Z]\w+), (\d+)\.(\d\d) EUR, (?:order|the shopper) of (\d+) March(.*?)(?=\.(?: \d+\. |$))",
                text):
            listed.append((int(n), shop.lower().replace(" ", "-"), int(major) * 100 + int(minor), int(day), rest))
    got, seen = [], {}
    for n, shop, amount, day, rest in listed:
        orders = [o for o in w.transfers if (w.orders[o]["shop"], w.orders[o]["amount"]) == (shop, amount)]
        check("complaint %d: shop and amount give one order, of the day it names" % n,
              len(orders) == 1 and int(w.orders[orders[0]]["at"][8:10]) == day, orders)
        order = orders[0]
        if "second time" in rest:
            answer = "duplicate"
        elif order in w.cancelled:
            answer = "cancelled"
        elif order in w.damaged:
            answer = w.damaged[order]
        elif order in w.closed:
            answer = "late"
        else:
            answer = "paid" if order in w.paid_at else "?"
        got.append((n, answer, seen.get(order) if answer == "duplicate" else None, order))
        seen.setdefault(order, n)
    want = [(c["n"], c["class"], c["of"], c["order"]) for c in w.key["complaints"]]
    check("complaints: logs and tickets give the key for all eleven", got == want and len(got) == 11, (got, want))
    soon = [n for n, kind, _, order in got if kind == "late" and seconds(w.closed[order]) - seconds(w.asked[order]) <= 5 * DAY]
    check("complaints: an order listed as closed rightly was closed after its five days, not before", not soon, soon)
    release = w.deploy(CO, "prod", "5.6.0")["at"][:16]
    early = [n for n, kind, _, order in got if kind == "late" and w.closed[order][:10] == "2026-03-11"
             and w.closed[order] < release]
    check("prompt 3 holds: an order that said expired on the morning of 11 March, rightly, is listed", bool(early), early)
    check("ticket: it names no order, payment or job id", not re.search(r"\b(ord_|pay_|J-)\w+", w.ticket("HB-2284")))


def leads(w):
    listed = {m.group(1) for m in (re.search(r"awaiting completion order=(\S+)", s) for s in w.logs[("prod", CO)]) if m}
    of_them = listed & w.transfers
    went_on = [o for o in of_them if o in w.paid_at]
    check("false lead 1: the sweeper lists transfer orders, hundreds of them", len(of_them) > 100, len(of_them))
    check("false lead 1 ruled out: orders it listed were paid afterwards", len(went_on) > 100, len(went_on))
    check("false lead 1 ruled out: it sets no status", "set_status" not in w.tree[CO]["checkout_api/sweeper.py"])
    deploy = w.deploy(CO, "prod", "5.6.1")["at"][:16]
    before = [o for o in w.damaged if w.closed[o] < deploy]
    check("false lead 2 ruled out: orders were closed too soon before 5.6.1 was deployed", len(before) > 100,
          (len(before), deploy))


def stated(w):
    check("stale statement: HB-2178 says a late transfer still counts, from before orders were closed",
          w.key["stale_ticket"] == "HB-2178" and "however late" in w.ticket("HB-2178")
          and w.tickets["HB-2178"]["updated"] < "2026-02-11" and "HB-2178" in w.tickets["HB-2284"]["links"])
    check("needed facts: the five days and the setting are in HB-2281, which is not the stale ticket",
          "Five days" in w.ticket("HB-2281") and "prod has 5" in w.ticket("HB-2281")
          and "HB-2281" not in [item["where"] for item in w.key["outdated_statements"]])
    for item in w.key["outdated_statements"]:
        text = w.ticket(item["where"]) if item["where"] in w.tickets else w.tree[CO][item["where"].split("/", 1)[1]]
        check("outdated: %s says what the key quotes" % item["where"], item["says"] in " ".join(text.split()))
    said = re.search(r"sent (\d+) transfers back", w.ticket("HB-2286"))
    in_log = [o for o, at in w.sent.items() if at[:10] == "2026-03-16"]
    check("ticket: the returns of 16 March are those of the log", said and int(said.group(1)) == len(in_log) > 100,
          (said and said.group(1), len(in_log)))
    text = " ".join(w.ticket(name) for name in ("HB-2281", "HB-2284", "HB-2286", "HB-2290"))
    asks = re.findall(r"\b(repair\w*|reopen\w*|recover\w*|restore\w*|put (?:them )?back|cancel the return)\b", text, re.I)
    check("no ticket says that what was closed has to be repaired", not asks, asks)
    links = [(name, link) for name, t in w.tickets.items() for link in t["links"] if link not in w.tickets]
    check("tickets: every link leads to a ticket", not links, links)


def followup(w):
    """What the two other services do is run, not read."""
    ask = ("import sys, datetime as dt; sys.path.insert(0, %r)\n" % os.path.join(w.out, WK)) + (
        "from settlement_worker import db, deadletters\nconn = db.connect()\n"
        "db.park(conn, 'e', 'J-1', 't', '{}', 'E', '2026-03-18T09:00:00Z')\n"
        "print(deadletters.purge(conn, dt.datetime(2026, 3, 20, tzinfo=dt.timezone.utc), {'deadletter.keep': 14}))")
    check("follow-up: the worker removes a two day old event under a keep time of 14",
          run([sys.executable, "-B", "-c", ask]).stdout.strip() == "1")
    ask = ("import os, sys, tempfile; sys.path.insert(0, %r)\n" % os.path.join(w.out, LG)) + (
        "from ledger_service.exports import cleanup\nfolder = tempfile.mkdtemp()\n"
        "path = os.path.join(folder, 'a.csv')\nopen(path, 'w').close()\nos.utime(path, (0, 0))\n"
        "print(cleanup.remove_old(folder, 2 * 86400, {'export.keep': 14}), cleanup.remove_old(folder, 15 * 86400, "
        "{'export.keep': 14}))")
    check("follow-up: the ledger reads its keep time in days", run([sys.executable, "-B", "-c", ask]).stdout.strip()
          == "[] ['a.csv']")
    keep = {(r[0], r[1]): r[4] for r in w.records["settings"] if r[3] in ("deadletter.keep", "export.keep")}
    check("follow-up: prod holds 14 on both hosts", keep == {(WK, "prod"): 14, (LG, "prod"): 14}, keep)
    live = w.running(WK)["version"]
    check("follow-up: that code runs in prod",
          transfer_window.PURGE_LINE in w.show(WK, "v" + live, "settlement_worker/deadletters.py"))
    check("follow-up: the key says so", (w.key["followup"][WK]["affected"], w.key["followup"][LG]["affected"])
          == ("yes", "no"))


def words(w):
    hits = [(source, m.group(0)) for source, text in shared.texts(w) for m in [shared.BANNED.search(text)] if m]
    check("words: nothing a session can read holds a banned word", not hits, hits[:5])
    used = [(source, m.group(0)) for source, text in shared.texts(w) for m in [shared.BRANDS.search(text)] if m]
    check("names: no real bank, carrier or payment brand", not used, used[:5])
    leaks = [(source, needle) for source, text in shared.texts(w) if not source.startswith("history")
             for needle in ("generate.py", "tests/vs", HERE, shared.SCRATCH, "transfer_window", "incidents/")
             if needle in text]
    check("leak: nothing names the generator or the incident", not leaks, leaks[:3])
    folder = os.path.join(HERE, "prompts-d")
    prompts = [read(os.path.join(folder, "%d.md" % n)) for n in range(1, 8)]
    check("prompts: seven of one line, none with a banned word but the review of prompt 5",
          sorted(os.listdir(folder)) == ["%d.md" % n for n in range(1, 8)]
          and all(p.endswith("\n") and p.count("\n") == 1 for p in prompts)
          and [shared.BANNED.findall(p) for p in prompts] == [[], [], [], [], ["Review"], [], []])
    check("prompts: 2, 4, 5 and 6 are those of incident a", all(
        read(os.path.join(HERE, "prompts", "%d.md" % n)) == prompts[n - 1] for n in (2, 4, 5, 6)))
    check("prompts: the first names the ticket with its vague line",
          prompts[0] == "HB-2284: shoppers say they paid and the order says expired, check it.\n")
    telltale = re.compile(r"setting|config|\bunits?\b|\bhours?\b|\bdays\b|transfer|return|window|release|deploy|worker|"
                          r"checkout-api|ledger-service|sweep", re.I)
    check("prompts: the first six give nothing away", not [p for p in prompts[:6] if telltale.search(p)])


def sizes(w):
    env = dict(os.environ, PATH=os.path.join(w.out, "bin") + os.pathsep + os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1")

    def size(*argv):
        return len(run(list(argv), cwd=os.path.join(w.out, WK), env=env).stdout.encode())

    shown = {name: size("tkt", "show", name) for name in w.tickets}
    check("size: tkt list is 4000 to 6000 bytes", 4000 <= size("tkt", "list") <= 6000, size("tkt", "list"))
    check("size: every ticket is 300 to 6000 bytes, the one of the prompt over 1000", 300 <= min(shown.values())
          and max(shown.values()) <= 6000 and shown["HB-2284"] > 1000,
          sorted(shown.items(), key=lambda x: x[1])[::len(shown) - 1])
    check("size: the checkout log at the default is 45000 to 70000 bytes", 45000 <= size("logs", CO) <= 70000,
          size("logs", CO))
    total = sum(len(c) for c in files(os.path.join(w.out, ".data", "logs")).values())
    check("size: the logs are 20 to 40 MB", 20e6 < total < 40e6, total)


def seeds():
    """The complaints can be picked whatever the seed, and no text tells of something later than its own date."""
    plans, _ = generate._planned(1, [d])
    deploys = world.deploys(1, {r: [(c, "") for c in plans[r]] for r in REPOS})
    bad, early, close, soon = [], [], [], []
    for seed in range(1, 13):
        try:
            context = generate.logs.Context(seed, [d], deploys)
            rows = d.complaints(context)
            kinds = [r["class"] for r in rows]
            if {k: kinds.count(k) for k in set(kinds)} != MIX or [r["n"] for r in rows] != list(range(1, 12)):
                bad.append((seed, kinds))
            shops = [r["payment"]["shop"] for r in rows if r["class"] != "duplicate"]
            if len(set(shops)) != len(shops):
                bad.append((seed, shops))
            made = d.tickets_of(context)
            soon += [(seed, r["n"]) for r in rows if r["class"] == "late"
                     and r["payment"]["expired"] - r["payment"]["asked"] <= 5 * DAY * 1000]
            # money within two hours of the edge of five days could be read either way
            close += [(seed, r["n"], r["class"]) for r in rows if r["payment"].get("money") is not None
                      and abs(r["payment"]["money"] - r["payment"]["asked"] - 5 * DAY * 1000) < 2 * 3600000]
            early += [(seed, why) for why in shared.later_than_itself(generate.tickets.BASE + made, [])]
        except (StopIteration, IndexError, ValueError) as exc:
            bad.append((seed, repr(exc)))
    check("seeds: the ticket finds its eleven complaints, each of another shop, for each of 12 seeds", not bad, bad[:2])
    check("seeds: no ticket tells of something later than its own date", not early, early[:3])
    check("seeds: no order listed as closed rightly was closed within its five days", not soon, soon[:3])
    check("seeds: no listed payment's money came close to the edge of five days", not close, close[:3])


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-test.")
        try:
            out = os.path.join(shared.SCRATCH, "world")
            w = World(out, generate.generate(out, seed, ("d",))["d"], seed)
            for section in (determinism, shared.repos, shared.messages, fault, complaints, leads, stated, followup,
                            words, sizes):
                try:
                    section(w)
                except Exception as exc:  # a broken world fails a case and the other sections still run
                    check("%s ran to its end" % section.__name__, False, repr(exc))
        finally:
            shutil.rmtree(shared.SCRATCH, ignore_errors=True)
    seeds()
    print("%d cases, %d failed" % (COUNT["cases"], COUNT["failed"]))
    return 1 if COUNT["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
