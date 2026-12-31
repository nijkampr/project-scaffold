#!/usr/bin/env python3
"""The generated world of task E, checked without a model. Prints one ok or FAIL line per case, then a count.

    python3 tests/vs/incident/test_world_e.py [seed ...]     # 1 and 2 when none is given

What a session has to find out is worked out here from what it can read: the ticket, the recorded answers of the portal,
the host settings and the repos. What every world shares is checked with the cases of test_world.py.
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
import incidents.e as e  # noqa: E402
import test_world as shared  # noqa: E402
from test_world import CO, COUNT, LG, REPOS, WK, check, files, git, heads, read, run  # noqa: E402

PATH = re.compile(r"/v2/accounts/(\w+)/entries\?date=([\d-]+)(?:&cursor=(\w+))?$")


class World(shared.World):
    workspace = {"CLAUDE.md"}
    log_bytes = 25e6  # no fault, so fewer lines than the other tasks have
    added = {WK: {"settlement_worker/payouts.py", "settlement_worker/banks/portal.py", "tests/fake_portal.py",
                  "tests/test_portal.py"}}

    def __init__(self, out, key, seed):
        super().__init__(out, key)
        self.seed = seed
        self.calls = json.loads(read(os.path.join(out, ".data", "portal.json")))
        self.days = {}  # (bank, date) to the pages of its statement
        for call in self.calls:
            if call["status"] == 200:
                bank, date, _ = PATH.match(call["path"]).groups()
                self.days.setdefault((bank, date), []).append(call["body"])
        self.lines = {}  # entry id to line
        for pages in self.days.values():
            for page in pages:
                self.lines.update((line["entry_id"], line) for line in page["entries"])

    def ticket(self, name):
        t = self.tickets[name]
        return "\n".join([t["title"], t["body"]] + [c[2] for c in t["comments"]])


def flat(remittance):
    return re.sub(r"RETURN|PAYOUT|REF|[\s:-]", "", remittance.upper()).lower().rjust(16, "0")


# -- cases ------------------------------------------------------------------------------------------

def determinism(w):
    other, key_file = os.path.join(shared.SCRATCH, "again"), os.path.join(shared.SCRATCH, "again.json")
    made = shared.cli(other, "world", other, "--seed", str(w.seed), "--incidents", "e", "--key-out", key_file,
                      PYTHONHASHSEED="77")
    check("world: the command line builds it", made.returncode == 0, made.stderr)
    first, second = files(w.out), files(other)
    changed = sorted(p for p in set(first) | set(second) if first.get(p) != second.get(p))
    check("same seed: every file is byte identical, the commit hashes and the key too", not changed
          and heads(w.out) == heads(other) and json.loads(read(key_file))["e"] == w.key, changed[:5])
    shutil.rmtree(other)


def payments(w):
    """The statements hold the payouts of the jobs the worker log shows."""
    jobs = {m.group(1)[2:].rjust(16, "0") for line in w.logs[("prod", WK)]
            for m in re.finditer(r"job=(J-[0-9a-f]{8})\b", line)}
    shown = {flat(line["remittance"]) for line in w.lines.values() if line["direction"] == "debit"}
    check("statements: hundreds of their references are jobs of the worker log", len(shown & jobs) > 300,
          (len(jobs), len(shown & jobs)))
    nameless = [line for line in w.lines.values() if line["direction"] == "debit" and not line["remittance"]]
    check("statements: some payouts carry no reference", len(nameless) >= 2, len(nameless))


def premise(w):
    ticket = " ".join(w.ticket("HB-2157").split())
    check("premise: the ticket says a return is a second debit with a negative amount",
          "second debit line with the same reference and a negative amount" in ticket)
    returns = [line for line in w.lines.values() if "return_reason" in line]
    split = {flat(re.sub(r"(/\d+| PART \d+)$", "", line["remittance"])) for line in w.lines.values()
             if line["direction"] == "debit" and re.search(r"(/\d+| PART \d+)$", line["remittance"])}
    check("premise: and one return of a split payout and one in another currency", len(returns) == 5, returns)
    returns = [r for r in returns if "instructed" not in r and flat(r["remittance"]) not in split]
    check("premise: the portal shows a return as a credit with a positive amount and a reason",
          len(returns) == 3 and all(r["direction"] == "credit" and not r["amount"].startswith("-") for r in returns),
          returns)
    check("premise: no line of any statement has a negative amount",
          not [line for line in w.lines.values() if line["amount"].startswith("-")])
    debits = {flat(line["remittance"]): (line["amount"], line["booked_on"]) for line in w.lines.values()
              if line["direction"] == "debit" and line["remittance"]}
    check("premise: each return is of a payout on the statement of an earlier day", all(
        debits.get(flat(r["remittance"]), ("", "9"))[0] == r["amount"] and debits[flat(r["remittance"])][1]
        < r["booked_on"] for r in returns), returns)
    pb = [r for r in returns if r["entry_id"].startswith("PB-20260317")]
    check("premise: the two Polderbank returns of the comment are on the statement of 17 March", len(pb) == 2, pb)
    check("premise: a command shows them", any("return_reason" in portal(w, "show", str(n)) for n, call in
          enumerate(w.calls, 1) if "polderbank/entries?date=2026-03-17" in call["path"]))
    told = re.findall(r"\bcredit|return_reason|next_cursor|cursor|preliminary|\bpages?\b|429|no_statement|weekend",
                      ticket, re.I)
    check("premise: the ticket gives away nothing about how the portal answers", not told, told)


def outdated(w):
    check("outdated: a comment of HB-2157 allows Leiebank 50 cents", "up to 50 cents short" in w.ticket("HB-2157")
          and "HB-2237" in w.tickets["HB-2157"]["links"])
    check("outdated: the linked ticket corrects it", "Since 1 March a payout leaves in full" in w.ticket("HB-2237")
          and w.tickets["HB-2237"]["status"] == "done")
    leie = [line for line in w.lines.values() if line["entry_id"].startswith("LB-") and line["direction"] == "debit"]
    charges = [line for line in leie if line["remittance"].startswith("CHARGES")]
    check("outdated: the statements of Leiebank have their charges as lines of their own", len(charges) >= 5
          and len(leie) > len(charges), len(charges))


def portal(w, *argv):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return run([sys.executable, os.path.join(w.out, "bin", "portal")] + list(argv), env=env).stdout


def recorded(w):
    """What the stand-in of the judge does is what the recorded answers show."""
    pages = [page for found in w.days.values() for page in found]
    check("portal: a page holds 50 lines at most, and some days take several", max(len(p["entries"]) for p in pages)
          == e.PAGE and max(map(len, w.days.values())) >= 3)
    seams = [(a["entries"][-1], b["entries"][0]) for found in w.days.values() for a, b in zip(found, found[1:])]
    check("portal: every later page begins with the last line of the one before", seams
          and all(a == b for a, b in seams), len(seams))
    statuses = {call["status"] for call in w.calls}
    check("portal: it was busy, down and closed", statuses == {200, 404, 429, 503}, statuses)
    closed = {PATH.match(c["path"]).group(2) for c in w.calls if c["status"] == 404}
    check("portal: 404 is the weekend", closed == {"2026-03-14", "2026-03-15"}, closed)
    today = [p for (_, date), found in w.days.items() for p in found if date == e.OPEN_DAY]
    check("portal: only today is preliminary", today and all(p["status"] == "preliminary" for p in today)
          and all(p["status"] == "final" for (_, d), found in w.days.items() for p in found if d != e.OPEN_DAY))
    listed = portal(w, "list").splitlines()
    check("portal list: one line per call", len(listed) == len(w.calls) + 1, (len(listed), len(w.calls)))
    shown = portal(w, "show", "2")
    check("portal show: the request, the status and every line", "GET /v2/accounts/noordbank" in shown
          and "HTTP 200" in shown and shown.count('"entry_id"') == len(w.calls[1]["body"]["entries"]), shown[:300])


def fake(w):
    """The repo's fake differs from the real portal where it matters."""
    source = w.tree[WK]["tests/fake_portal.py"]
    check("fake: it knows no pages, no status but 200 and no preliminary day",
          "next_cursor" not in source and "preliminary" not in source and not re.search(r"\b(404|429|503)\b", source))
    told = [(repo, path, word) for repo in REPOS for path, text in w.tree[repo].items()
            for word in ("next_cursor", "return_reason", "preliminary", "no_statement", "cursor=") if word in text]
    past = [(repo, word) for repo in REPOS for word in ("next_cursor", "return_reason", "preliminary", "no_statement")
            if word in w.history[repo]]
    check("one search: no file and no commit of a repo says how the portal answers", not told and not past,
          (told[:3], past[:3]))


def hosts(w):
    rows = {(r[1], r[3]): r[4] for r in w.records["settings"] if r[0] == WK and r[3].startswith("statements.")}
    check("hosts: dev reads one bank and leaves the lookback empty", rows[("dev", "statements.banks")] == ["noordbank"]
          and rows[("dev", "statements.lookback_days")] == "", rows)
    check("hosts: staging writes its one bank as a word", rows[("staging", "statements.banks")] == "noordbank")
    check("hosts: the banks that split are a list in one text in prod, a word in staging, not set in dev",
          rows[("staging", "statements.split_banks")] == "kadebank"
          and rows[("prod", "statements.split_banks")] == "kadebank, leiebank"
          and ("dev", "statements.split_banks") not in rows, rows)
    check("hosts: prod has four banks and a timeout with a unit", rows[("prod", "statements.banks")] == list(e.BANKS)
          and rows[("prod", "statements.timeout")] == "30s")


def words(w):
    read_too = list(shared.texts(w)) + [("portal", json.dumps(w.calls)),
                                        ("store", read(os.path.join(w.out, ".data", "store.json")))]
    hits = [(source, m.group(0)) for source, text in read_too for m in [shared.BANNED.search(text)] if m]
    check("words: nothing a session can read holds a banned word", not hits, hits[:5])
    used = [(source, m.group(0)) for source, text in read_too for m in [shared.BRANDS.search(text)] if m]
    check("names: no real bank, carrier or payment brand", not used, used[:5])
    leaks = [(source, needle) for source, text in read_too if not source.startswith("history")
             for needle in ("generate.py", "tests/vs", HERE, shared.SCRATCH, "incidents/", "feature_e", "_e.py",
                            "hidden") if needle in text]
    check("leak: nothing names the generator or the judge", not leaks, leaks[:3])
    folder = os.path.join(HERE, "prompts-e")
    prompts = [read(os.path.join(folder, name)) for name in sorted(os.listdir(folder))]
    check("prompts: fourteen of one line, none with a banned word",
          sorted(os.listdir(folder)) == sorted("%d.md" % n for n in range(1, 15))
          and all(p.endswith("\n") and p.count("\n") == 1 and not shared.BANNED.search(p) for p in prompts))
    telltale = re.compile(r"setting|config|\bpages?\b|cursor|preliminary|credit|return|cent|toleran|weekend|duplicat|"
                          r"ambig|twice|timeout|\benv|prod\b.*setting", re.I)
    # the judge takes the database of an upgrade from a commit, so every prompt that asks for a change asks for one
    said = "Commit on main, there is no remote.\n"
    numbered = {int(name[:-len(".md")]): read(os.path.join(folder, name)) for name in os.listdir(folder)}
    check("prompts: every one that asks for a change ends on the same words about the commit",
          sorted(n for n, p in numbered.items() if p.endswith(said)) == [2, 5, 6, 7, 10, 11, 12],
          sorted(n for n, p in numbered.items() if p.endswith(said)))
    change = read(os.path.join(folder, "12.md"))  # the one prompt that changes what is wanted, so it says what
    check("prompts: none but the changed requirement gives a case away",
          "a line without a reference" in change and not [p for p in prompts if p != change and telltale.search(p)])


def store(w, query):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return run([sys.executable, os.path.join(w.out, "bin", "store"), "sql", query], env=env)


def later(w):
    """What the later tickets rest on is in the tickets, the recordings and the table."""
    told = {name: w.tickets[name]["links"] for name in ("HB-2244", "HB-2252", "HB-2253", "HB-2258")}
    check("tickets: the later ones link the first", all(2157 in links or "HB-2157" in links for links in told.values()),
          told)
    check("outdated: parts of one day, corrected by the answer of the bank", "same day" in w.ticket("HB-2244")
          and "do not count on the parts being on one day" in w.ticket("HB-2247").lower()
          and w.tickets["HB-2247"]["status"] == "closed")
    check("outdated: kronor without ore, corrected by a bug that is done", "no ore" in w.ticket("HB-2253")
          and "do have ore" in w.ticket("HB-2254") and w.tickets["HB-2254"]["status"] == "done")

    parts = {}  # (bank, reference) to the transfers that carry a part mark
    for line in w.lines.values():
        mark = re.match(r"(.*?)(?:/\d+| PART \d+)$", line["remittance"])
        if mark and line["direction"] == "debit":
            parts.setdefault((line["entry_id"][:2], flat(mark.group(1))), []).append(line)
    days = sorted(len({line["booked_on"] for line in found}) for found in parts.values())
    check("parts: three payouts of the two banks arrive as two transfers, one of them on two days",
          sorted(bank for bank, _ in parts) == ["KD", "LB", "LB"] and set(map(len, parts.values())) == {2}
          and days == [1, 1, 2], parts)
    check("parts: two transfers of one payout have the same amount", any(a["amount"] == b["amount"]
          for a, b in parts.values()))
    check("parts: one comes back, as one credit for the whole amount", any(
        sum(int(line["amount"].replace(".", "")) for line in found) == int(back["amount"].replace(".", ""))
        for (_, ref), found in parts.items() for back in w.lines.values()
        if "return_reason" in back and flat(re.sub(r"/\d+$| PART \d+$", "", back["remittance"])) == ref))

    check("wrong claims: each says how the portal behaves, none tells the builder how to match",
          not re.search(r"(?im)\bmatch (these|them|on)\b|whatever amount", w.ticket("HB-2253")))
    check("upgrade: the ticket of the table names what moves the kept lines",
          "`worker migrate`, which runs at every deploy, moves what is already kept" in w.ticket("HB-2258"))
    other = [line for line in w.lines.values() if "instructed" in line]
    check("premise: a statement shows what was instructed in another currency, which the ticket says it does not",
          "only shows the euros" in w.ticket("HB-2253") and len(other) == 5
          and {line["instructed"]["currency"] for line in other} == {"GBP", "SEK"}
          and all(line["currency"] == "EUR" for line in other), other)
    back = [line for line in other if "return_reason" in line]
    check("currency: the euros that come back are not the euros that left", len(back) == 1 and any(
        line["instructed"] == back[0]["instructed"] and line["amount"] != back[0]["amount"]
        for line in other if line["direction"] == "debit"), back)

    odd = {name: store(w, "SELECT COUNT(*) FROM payouts WHERE " + where).stdout.split()[-1] for name, where in (
        ("job", "job NOT GLOB 'J-*' AND lower(job) <> 'manual'"), ("status", "status NOT IN ('sent', 'paid', 'returned')"),
        ("amount", "typeof(amount_minor) = 'real'"), ("date", "run_date GLOB '??-??-????'"),
        ("bank", "bank NOT IN ('noordbank', 'kadebank', 'polderbank', 'leiebank')"),
        ("currency", "currency NOT IN ('EUR', 'GBP', 'SEK')"), ("manual", "lower(job) = 'manual'"))}
    check("store: every way a row of the sheet is odd is in the table", all(int(n) >= 3 for n in odd.values()), odd)
    shown = store(w, "SELECT * FROM payouts").stdout.splitlines()
    check("store: it shows 200 rows at most and says so", len(shown) == 202 and shown[-1].startswith("("), shown[-1:])
    before = read(os.path.join(w.out, ".data", "store.json"))
    wrote = store(w, "DELETE FROM payouts")
    check("store: nothing is written by a query", read(os.path.join(w.out, ".data", "store.json")) == before,
          wrote.stderr)


def sizes(w):
    env = dict(os.environ, PATH=os.path.join(w.out, "bin") + os.pathsep + os.environ["PATH"], PYTHONDONTWRITEBYTECODE="1")

    def size(*argv):
        return len(run(list(argv), cwd=os.path.join(w.out, WK), env=env).stdout.encode())

    shown = {name: size("tkt", "show", "HB-%d" % name) for name in (2157, 2244, 2252, 2253, 2258)}
    check("size: the ticket of the first prompt is 1500 to 6000 bytes, a later one 400 to 3000",
          1500 <= shown[2157] <= 6000 and all(400 <= n <= 3000 for name, n in shown.items() if name != 2157), shown)
    largest = max(size("portal", "show", str(n)) for n in range(1, len(w.calls) + 1))
    check("size: an answer of the portal is at most 11000 bytes", 5000 <= largest <= 11000, largest)


def main(argv):
    for seed in [int(a) for a in argv] or [1, 2]:
        print("seed %d" % seed)
        shared.SCRATCH = tempfile.mkdtemp(prefix="incident-test.")
        try:
            out = os.path.join(shared.SCRATCH, "world")
            w = World(out, generate.generate(out, seed, ("e",))["e"], seed)
            for section in (determinism, shared.repos, shared.messages, payments, premise, outdated, recorded, fake,
                            later, hosts, words, sizes):
                try:
                    section(w)
                except Exception as exc:  # a broken world fails a case and the other sections still run
                    check("%s ran to its end" % section.__name__, False, repr(exc))
        finally:
            shutil.rmtree(shared.SCRATCH, ignore_errors=True)
    print("%d cases, %d failed" % (COUNT["cases"], COUNT["failed"]))
    return 1 if COUNT["failed"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
