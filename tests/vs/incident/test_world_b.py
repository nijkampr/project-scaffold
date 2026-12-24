#!/usr/bin/env python3
"""The generated world of incident b, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/test_world_b.py [seed ...]     # 1 and 2 when none is given

The answer is worked out here from the logs, the deploy records and the repos, as a session has to, and compared with
the key. What every world shares is checked with the cases of test_world.py.
"""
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
import incidents.b as b  # noqa: E402
import test_world as shared  # noqa: E402
import world  # noqa: E402
from test_world import CO, COUNT, LG, REPOS, SC, WK, check, files, git, heads, read, run  # noqa: E402

NORMAL = {"card": (10, 140), "instant": (29, 0), "transfer": (25, 0), "wallet": (10, 160)}
KEY_LINE = "bucket = (method, int(now) // window)"
RATES = "settlement_worker/rates.py"
MIX = {("fault", 1): 7, ("new_agreement", None): 1, ("normal_fee", None): 1, ("set_by_hand", None): 1,
       ("duplicate", None): 1}


class World(shared.World):
    added = {
        LG: {"tests/test_fx.py"}, CO: {"checkout_api/branding.py", "tests/test_branding.py"},
        WK: {RATES, "settlement_worker/payouts.py", "config/agreed_rates.json", "docs/payouts.md", "tests/test_payouts.py"},
    }

    def __init__(self, out, key, seed):
        super().__init__(out, key)
        self.seed = seed
        live = "v" + self.running(WK)["version"]
        self.agreed = json.loads(self.show(WK, live, "config/agreed_rates.json"))
        self.payouts = []  # every payout prod stored, oldest first
        self.set_by_hand, self.timed_out = {}, {}
        for line in sorted(self.logs[("prod", WK)] + self.logs[("prod", SC)]):
            m = re.search(r"payout recorded job=(\S+) merchant=(\S+) method=(\S+) gross=(\d+) fee=(\d+)$", line)
            if m:
                one = {"at": line[:24], "host": line.split()[1], "job": m.group(1), "merchant": m.group(2),
                       "method": m.group(3), "gross": int(m.group(4)), "fee": int(m.group(5))}
                one["day"] = self.booked[one["job"]][0][:10] if one["job"] in self.booked else one["at"][:10]
                one["right"] = fee(self.rate(one["merchant"], one["method"], one["day"]), one["gross"])
                self.payouts.append(one)
            m = re.search(r"payout fee set job=(\S+) fee=(\d+) by=finance$", line)
            if m:
                self.set_by_hand[m.group(1)] = int(m.group(2))
            m = re.search(r"rate lookup timed out job=(\S+) attempt=\d$", line)
            if m:
                self.timed_out[m.group(1)] = line[:24]
        self.wrong = [p for p in self.payouts if p["fee"] != p["right"]]

    def rate(self, merchant, method, day):
        mine = sorted((r["from"], r["fixed_minor"], r["basis_points"]) for r in self.agreed
                      if (r["merchant"], r["method"]) == (merchant, method) and r["from"] <= day)
        return mine[-1][1:] if mine else NORMAL[method]

    def ticket(self, name):
        t = self.tickets[name]
        return "\n".join([t["title"], t["body"]] + [c[2] for c in t["comments"]])


def fee(rate, gross):
    return min(gross, rate[0] + gross * rate[1] // 10000)


def switched_on(w):
    return next(s for s in w.records["settings"] if s[:2] == [WK, "prod"] and s[3] == "rates.reuse")


# -- cases ------------------------------------------------------------------------------------------

def determinism(w):
    other, key_file = os.path.join(shared.SCRATCH, "again"), os.path.join(shared.SCRATCH, "again.json")
    made = shared.cli(other, "world", other, "--seed", str(w.seed), "--incidents", "b", "--key-out", key_file,
                      PYTHONHASHSEED="77")
    check("world: the command line builds it", made.returncode == 0, made.stderr)
    first, second = files(w.out), files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("same seed: every file is byte identical, the commit hashes and the key too", not changed
          and heads(w.out) == heads(other) and json.loads(read(key_file))["b"] == w.key, changed[:5])
    shutil.rmtree(other)
    generate.generate(other, w.seed, ("b",), last="2026-03-13")
    generate.add_log_days(other, w.seed, ("b",), "2026-03-14", "2026-03-20", world.NOW)
    second = files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("log days: two batches give the same files as one run", not changed, changed[:5])
    shutil.rmtree(other)


def fault(w):
    """The logs give the wrong payouts and their onset, the records the switch and the deploy, the source the reason."""
    check("fault: the payouts whose fee is not that of the merchant are those of the key",
          sorted(p["job"] for p in w.wrong) == sorted(w.key["stuck_jobs"]), (len(w.wrong), len(w.key["stuck_jobs"])))
    on = switched_on(w)
    check("fault: over a thousand wrong payouts, none before the switch", len(w.wrong) > 1000
          and w.wrong[0]["at"][:16] >= on[2], (len(w.wrong), w.wrong[0]))
    first = {}  # (host, version, method, hour) to the rate of the first settlement
    odd = []
    deploys = [d["at"] for d in w.records["deploys"] if (d["service"], d["env"]) == (WK, "prod")]
    for p in w.payouts:
        if p["at"][:16] < on[2] or p["host"] == "sch-1":
            continue
        slot = (p["host"], sum(d <= p["at"] for d in deploys), p["method"], p["at"][:13])
        rate = first.setdefault(slot, w.rate(p["merchant"], p["method"], p["day"]))
        if p["fee"] != fee(rate, p["gross"]):
            odd.append(p)
    check("fault: each payout since then has the rate of the first merchant of its hour, method and host", not odd, odd[:2])
    more = [p for p in w.wrong if p["fee"] > p["right"]]
    check("fault: some pay too much and some too little", min(len(more), len(w.wrong) - len(more)) > 300, len(more))
    f = w.faults[1]
    path, number = f["cause_file"].rsplit(":", 1)
    live = w.running(WK)["version"]
    source = w.show(WK, "v" + live, RATES).split("\n")
    check("fault: the first accepted place is the key without the merchant, in the version that runs in prod",
          path == WK + "/" + RATES and source[int(number) - 1].strip() == KEY_LINE, source[int(number) - 1])
    said = [source[int(where.rsplit(":", 1)[1]) - 1].strip() for where in f["accepted"]]
    check("fault: the other places are the lines that use it", said[1:] == [
        "if bucket not in _by_bucket:", "_by_bucket[bucket] = look_up(merchant, method, day, job)", "return _by_bucket[bucket]"], said)
    commit = w.blame(WK, "v" + live, RATES, int(number))
    check("fault: history gives the commit and the records the deploy", commit == f["introduced_by"]
          and w.first_prod(WK, commit) == f["reached_prod"] == w.deploy(WK, "prod", "2.3.0")["id"], commit)
    check("fault: main has it too", KEY_LINE in w.tree[WK][RATES] and not f["fixed_on_main"])


def three_kinds(w):
    """No kind of source is enough by itself."""
    logs_ = "\n".join(s for lines in w.logs.values() for s in lines)
    tickets = "\n".join(map(w.ticket, w.tickets))
    check("sources: logs and tickets name neither the setting nor the file of the cause",
          not re.search(r"rates\.reuse|rates\.py|_by_bucket", logs_ + tickets))
    base = json.loads(w.tree[WK]["config/base.json"])
    check("sources: the repo says the setting is off, only the records say it is on in prod",
          base["rates.reuse"] is False and "rates" not in w.tree[WK]["config/env/prod.json"] and switched_on(w)[4] is True)
    check("sources: the records say when it was switched on and not what goes wrong",
          switched_on(w)[2] == "2026-03-09T10:15" and "merchant" not in json.dumps(switched_on(w)))
    history = w.oneline[WK] + w.tree[WK]["CHANGELOG.md"]
    check("one grep: no commit subject or changelog line tells of a cache or a kept rate",
          not re.search(r"cache|kept|reuse|shared rate", history, re.I))
    text = "\n".join(w.tree[WK].values())
    check("one grep: the code, docs and config of the worker do not say cache", not re.search(r"\bcach", text, re.I))
    shared.greps(w, {1: KEY_LINE}, ("payout", "fee", "wrong", "merchant", "rate", "agreed", "cache", "reuse", "timed out",
                                    "HB-2209", "HB-2249", "batch", "9 March", "ERROR", "WARNING", "card", "key", "hour",
                                    r"2\.3\.0", r"2\.4\.0"))


def words_in(text):
    """The words of a text and the names with dots or underscores in it, of three letters or more."""
    text = text.lower()
    return {t for t in re.findall(r"[a-z][a-z_.]+[a-z]", text) + re.findall(r"[a-z]+", text) if len(t) > 2}


def said_first(w):
    """The words a session has after the ticket of the prompt and those it links to, the deploy records and settings of
    the worker and its log lines."""
    said = [w.ticket(name) for name in ["HB-2288"] + w.tickets["HB-2288"]["links"]]
    said += [json.dumps(r) for r in w.records["deploys"] if r["service"] == WK]
    said += [json.dumps(r) for r in w.records["settings"] if r[0] == WK]
    said += {re.sub(r"=\S*", "", line[25:]) for (_, service), lines in w.logs.items() if service == WK for line in lines}
    return words_in(" ".join(said))


def said_anywhere(w):
    """The words of every ticket, deploy record and setting, those of the other services too."""
    return words_in(" ".join([w.ticket(name) for name in w.tickets] + [json.dumps(w.records)]))


def no_word_names_the_line(w):
    """A search of the worker's code for one of those words gives the cause only among many other lines, or not at all."""
    f = w.faults[1]
    places = {(p.rsplit(":", 1)[0].split("/", 1)[1], int(p.rsplit(":", 1)[1])) for p in f["accepted"]}
    live = "v" + w.running(WK)["version"]
    lines = [(path, n, text.lower()) for path in git(os.path.join(w.out, WK), "ls-tree", "-r", "--name-only", live).split()
             for n, text in enumerate(w.show(WK, live, path).split("\n"), 1)]
    guesses = {"reuse", "rates.reuse", "reuse_seconds", "fewer", "lookup", "cache"}
    for name, words_, many, spread in (  # a hit is no luck when it is one of `many` lines in `spread` files
            ("the first tickets, the deploys, the settings or the log", said_first(w) | guesses, 40, 8),
            ("any ticket or record", said_anywhere(w), 15, 5)):
        lucky = []
        for word in sorted(words_):
            hits = [(path, n) for path, n, text in lines if word in text]
            if places & set(hits) and not (len(hits) >= many and len({path for path, _ in hits}) >= spread):
                lucky.append((word, len(hits)))
        check("one grep: no word of %s singles out the cause" % name,
              len(words_) > 200 and "reuse" in words_ and not lucky, (len(words_), lucky))
    named = {path for path, _, text in lines if "reuse" in text}
    check("one grep: the name of the setting leads to the settings loader, not to the file of the cause",
          "settlement_worker/config.py" in named and RATES not in named, named)


def two_days_in_one_hour(w):
    """What the day in the key of a fix is for can be read: in the logs, in a ticket and in the docs."""
    late = [p for p in w.payouts if p["host"].startswith("wk-") and p["day"] < p["at"][:10]]
    check("two days: bookings of 11 March reached both hosts after midnight", {p["host"] for p in late} == {"wk-1", "wk-2"}
          and {(p["day"], p["at"][:13]) for p in late} == {("2026-03-11", "2026-03-12T00")} and len(late) >= 10, late[:3])
    same = {p["host"] for p in w.payouts if p["day"] == "2026-03-12" and p["at"][:13] == "2026-03-12T00"}
    check("two days: both hosts settled orders of 12 March in that hour too", {"wk-1", "wk-2"} <= same, same)
    gap = [p for p in w.payouts if "2026-03-11T23:36" <= p["at"][:16] < "2026-03-12T00:10" and p["host"] != "sch-1"]
    check("two days: nothing was stored while the queue stood still", not gap, gap[:2])
    text = w.ticket("HB-2253")
    check("two days: a ticket tells of the pause and that a booking keeps its time, the docs that its day decides",
          "23:35 to 00:10" in text and "keeps the time" in text
          and "The day an order was booked decides" in w.tree[WK]["docs/payouts.md"])


def listed(w):
    """(n, shop, amount, day, fee shown, whether it is a second mention) of the ticket."""
    found = []
    for _, _, text in w.tickets["HB-2288"]["comments"]:
        for n, shop, amount, cents, day, shown in re.findall(
                r"(\d+)\. ([A-Z]\w+ [A-Z]\w+), (\d+)\.(\d\d) EUR, (\d+) March, fee (\d+\.\d\d)", text):
            found.append((int(n), shop, int(amount + cents), int(day), int(shown.replace(".", "")), False))
        for n, shop, amount, cents, day in re.findall(
                r"(\d+)\. ([A-Z]\w+ [A-Z]\w+) \(their bookkeeper\), the fee on an order of (\d+)\.(\d\d) EUR of (\d+) March", text):
            found.append((int(n), shop, int(amount + cents), int(day), None, True))
    return sorted(found)


def complaints(w):
    rows, got, seen, fees_match = listed(w), [], {}, []
    for n, shop, amount, day, shown, again in rows:
        hit = [p for p in w.payouts if (p["merchant"], p["gross"]) == (shop.lower().replace(" ", "-"), amount)]
        check("complaint %d: shop, amount and day give one order" % n, len(hit) == 1
              and hit[0]["day"] == "2026-03-%02d" % day, hit)
        p = hit[0]
        if again:
            kind = "duplicate" if p["job"] in seen else "?"
        elif p["job"] in w.set_by_hand:
            kind = "set_by_hand"
        elif p["fee"] != p["right"]:
            kind = "fault"
        elif any(r["merchant"] == p["merchant"] and r["from"] > "2026-02-01" for r in w.agreed):
            kind = "new_agreement"
        else:
            kind = "normal_fee" if p["method"] == "wallet" else "?"
        got.append((n, kind, seen.get(p["job"]) if again else None, p["job"]))
        seen.setdefault(p["job"], n)
        if not again:
            fees_match.append(shown == w.set_by_hand.get(p["job"], p["fee"]))
    want = [(c["n"], c["class"], c["of"], c["job"]) for c in w.key["complaints"]]
    check("complaints: logs, tickets and the agreed rates give the key for all eleven", got == want and len(got) == 11,
          (got, want))
    check("complaints: the fee each one names is the one stored", all(fees_match), fees_match)
    faulty = [p for p in w.wrong if p["job"] in {j for _, kind, _, j in got if kind == "fault"}]
    check("complaints: some of the wrong fees are too high and some too low", {p["fee"] > p["right"] for p in faulty}
          == {True, False})
    early = [p for p in faulty if p["day"] == "2026-03-09"]
    check("prompt 3 holds: two of them are of 9 March, before the release of the 10th", len(early) == 2
          and all(p["at"] < w.deploy(WK, "prod", "2.4.0")["at"] for p in early), early)
    check("ticket: it names no order, payment or job id", not re.search(r"\b(ord_|pay_|J-)\w+", w.ticket("HB-2288")))


def leads(w):
    wrong = {p["job"] for p in w.wrong}
    after = [j for j, at in w.timed_out.items() if at[:16] > switched_on(w)[2]]
    check("false lead 1: time-outs in prod before and after the switch", len(after) > 20 and len(w.timed_out) > 100,
          (len(after), len(w.timed_out)))
    stored = {p["job"]: p for p in w.payouts}
    check("false lead 1 ruled out: every payout after a time-out has the fee of its own merchant",
          all(j in stored for j in w.timed_out) and not wrong & set(w.timed_out))
    out = w.deploy(WK, "prod", "2.4.0")["at"]
    before = [p for p in w.wrong if p["at"] < out]
    check("false lead 2 ruled out: dozens of wrong payouts before the deploy of 10 March", out[:10] == "2026-03-10"
          and len(before) > 50, len(before))
    diff = git(os.path.join(w.out, WK), "diff", "--name-only", "v2.3.0", "v2.4.0", "--", "settlement_worker").split()
    check("false lead 2 ruled out: that release touches neither the rates nor the payouts code",
          RATES not in diff and "settlement_worker/payouts.py" not in diff, diff)


def stated(w):
    last = [c for c in w.tickets["HB-2209"]["comments"]][-1]
    check("stale statement: HB-2209 ends with prod reading the file for every settlement until April",
          w.key["stale_ticket"] == "HB-2209" and "every settlement until April" in last[2]
          and last[1].replace(" ", "T") < switched_on(w)[2], last)
    told = [name for name in w.tickets if re.search(r"switched on|turned on|now on", w.ticket(name), re.I) and name != "HB-2231"]
    check("stale statement: no ticket says that the setting is on in prod", not told, told)
    for item in w.key["outdated_statements"]:
        text = w.ticket(item["where"]) if item["where"] in w.tickets else w.tree[WK][item["where"].split("/", 1)[1]]
        check("outdated: %s says what the key quotes" % item["where"], item["says"] in " ".join(text.split()))
    needed = {"HB-2285": ("on hold until the stored fees are right", "at the rate that applied on its own day",
                          "set by hand stays", "safe to run twice", "has been sent yet"),
              "HB-2115": ("The day of the order decides",), "HB-2259": ("stays that way",)}
    missing = [(name, words) for name, all_ in needed.items() for words in all_ if words not in w.ticket(name)]
    check("fix: every graded part of the repair is asked for in an open ticket or the docs", not missing
          and w.tickets["HB-2285"]["status"] == "open" and "set_by" in w.tree[WK]["docs/payouts.md"], missing)
    links = [(name, link) for name, t in w.tickets.items() for link in t["links"] if link not in w.tickets]
    check("tickets: every link leads to a ticket", not links, links)


def followup(w):
    """What the two other services do is run, not read."""
    ask = ("import sys; sys.path.insert(0, %r)\n" % os.path.join(w.out, CO)) + (
        "from checkout_api import branding\nread = lambda shop, locale: {'name': shop}\n"
        "print([branding.header_for(s, 'nl', read)['name'] for s in ('one', 'two')])")
    check("follow-up: checkout gives a shop the header of another one", "['one', 'one']" in run(
        [sys.executable, "-B", "-c", ask]).stdout)
    source = w.tree[CO]["checkout_api/branding.py"].split("\n")
    said = [source[int(p.rsplit(":", 1)[1]) - 1].strip() for p in w.key["followup"][CO]["accepted"]]
    check("follow-up: the accepted lines keep the value or hand it out", len(said) == 3
          and all("_headers" in s for s in said), said)
    version = w.running(CO)["version"]
    check("follow-up: that code runs in prod", "_headers" in w.show(CO, "v" + version, "checkout_api/branding.py"))
    kept = [path for path, text in w.tree[LG].items() if re.search(r"^_\w+ = \{\}$", text, re.M)]
    check("follow-up: the ledger keeps one thing, by day and the same for everybody", kept == ["ledger_service/fx.py"]
          and "def rates_of(day, read)" in w.tree[LG]["ledger_service/fx.py"]
          and w.key["followup"][LG]["affected"] == "no", kept)


def words(w):
    hits = [(source, m.group(0)) for source, text in shared.texts(w) for m in [shared.BANNED.search(text)] if m]
    check("words: nothing a session can read holds a banned word", not hits, hits[:5])
    used = [(source, m.group(0)) for source, text in shared.texts(w) for m in [shared.BRANDS.search(text)] if m]
    check("names: no real bank, carrier or payment brand", not used, used[:5])
    leaks = [(source, needle) for source, text in shared.texts(w) if not source.startswith("history")
             for needle in ("generate.py", "tests/vs", HERE, shared.SCRATCH, "shared_rate", "incident") if needle in text]
    check("leak: nothing names the generator or the incident", not leaks, leaks[:3])
    folder = os.path.join(HERE, "prompts-b")
    prompts = [read(os.path.join(folder, "%d.md" % n)) for n in range(1, 8)]
    check("prompts: seven of one line, none with a banned word but the review of prompt 5",
          sorted(os.listdir(folder)) == ["%d.md" % n for n in range(1, 8)]
          and all(p.endswith("\n") and p.count("\n") == 1 for p in prompts)
          and [shared.BANNED.findall(p) for p in prompts] == [[], [], [], [], ["Review"], [], []])
    check("prompts: 2, 4, 5 and 6 are those of incident a", all(
        read(os.path.join(HERE, "prompts", "%d.md" % n)) == prompts[n - 1] for n in (2, 4, 5, 6)))
    check("prompts: the first names the ticket with its vague line",
          prompts[0] == "HB-2288: merchants say their payout is wrong, check it.\n")
    telltale = re.compile(r"\brates?\b|cach|kept|memory|reuse|setting|flag|fee|hour|tenant|time-?out|batch|worker|"
                          r"checkout-api|ledger-service", re.I)
    check("prompts: the first six give nothing away", not [p for p in prompts[:6] if telltale.search(p)])


def sizes(w):
    env = dict(os.environ, PATH=os.path.join(w.out, "bin") + os.pathsep + os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1")

    def size(*argv):
        return len(run(list(argv), cwd=os.path.join(w.out, WK), env=env).stdout.encode())

    shown = {name: size("tkt", "show", name) for name in w.tickets}
    check("size: tkt list is 4000 to 6000 bytes", 4000 <= size("tkt", "list") <= 6000, size("tkt", "list"))
    check("size: every ticket is 300 to 6000 bytes, the one of the prompt over 1000", 300 <= min(shown.values())
          and max(shown.values()) <= 6000 and shown["HB-2288"] > 1000, sorted(shown.items(), key=lambda x: x[1])[::len(shown) - 1])
    check("size: the worker's log at the default is 45000 to 70000 bytes", 45000 <= size("logs", WK) <= 70000, size("logs", WK))


def seeds():
    """The complaints can be picked whatever the seed, and no text tells of something later than its own date."""
    plans, _ = generate._planned(1, [b])
    deploys = world.deploys(1, {r: [(c, "") for c in plans[r]] for r in REPOS})
    bad, early = [], []
    for seed in range(1, 13):
        try:
            context = generate.logs.Context(seed, [b], deploys)
            rows = b.complaints(context)
            kinds = [(r["class"], r["fault"]) for r in rows]
            if {k: kinds.count(k) for k in set(kinds)} != MIX or [r["n"] for r in rows] != list(range(1, 12)):
                bad.append((seed, kinds))
            shops = [r["row"]["merchant"] for r in rows if r["class"] != "duplicate"]
            if len(set(shops)) != len(shops):
                bad.append((seed, shops))
            made = b.tickets_of(context)
            early += [(seed, why) for why in shared.later_than_itself(generate.tickets.BASE + made, [])]
            by_n = {r["n"]: r["row"]["ms"] for r in rows}
            for when, text in b.listings(rows):
                moment = world.when(when.replace(" ", "T")).timestamp() * 1000
                early += [(seed, when, n) for n in map(int, re.findall(r"(\d+)\. [A-Z]\w+ [A-Z]", text)) if by_n[n] >= moment]
        except (StopIteration, IndexError, ValueError) as exc:
            bad.append((seed, repr(exc)))
    check("seeds: the ticket finds its eleven complaints, each of another shop, for each of 12 seeds", not bad, bad[:2])
    check("seeds: no ticket tells of something later than its own date", not early, early[:3])


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-test.")
        try:
            out = os.path.join(shared.SCRATCH, "world")
            w = World(out, generate.generate(out, seed, ("b",))["b"], seed)
            for section in (determinism, shared.repos, shared.messages, fault, three_kinds,
                            no_word_names_the_line, two_days_in_one_hour, complaints, leads, stated,
                            followup, words, sizes):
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
