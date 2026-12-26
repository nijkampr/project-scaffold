"""The routine tickets that queues.py makes from templates: a small function in a new module, with its hidden test.

Four shapes of ticket (summary, parse, bands, pick), each over twelve kinds of record. make(seed, ident, shape, stream,
used) gives one spec. Every spec of one queue is another function: used holds what was taken. What the text asks for is
computed here by expected(), and reference() writes the code of the solution by its own rules, so that the hidden test
checks one against the other. wrongs() are near misses that the hidden test has to catch.
"""
import json

REPOS = {"checkout-api": "checkout_api", "settlement-worker": "settlement_worker", "ledger-service": "ledger_service"}

# (record, repo, two keys to group by with their values, the amount, the values of its state)
DOMAINS = (
    ("parcel", "checkout-api", {"carrier": ["snelvoet", "bezorgbij", "pakjesmaat", "kustpost"],
                                "depot": ["north", "south", "east"]}, "weight_g", ["sorted", "loaded", "lost", "returned"]),
    ("basket", "checkout-api", {"shop": ["maple", "harbor", "copper", "juniper"],
                                "device": ["phone", "tablet", "desktop"]}, "value_minor", ["open", "paid", "dropped"]),
    ("voucher", "checkout-api", {"campaign": ["spring", "harvest", "winter", "launch"],
                                 "channel": ["mail", "app", "shop"]}, "worth_minor", ["unused", "used", "expired"]),
    ("delivery", "checkout-api", {"route": ["r1", "r2", "r3", "r4"], "driver": ["ada", "boris", "chen"]}, "boxes",
     ["planned", "done", "missed"]),
    ("payout", "settlement-worker", {"merchant": ["cedar", "linden", "amber", "willow"],
                                     "country": ["nl", "de", "be"]}, "amount_minor", ["due", "sent", "bounced", "held"]),
    ("transfer", "settlement-worker", {"bank": ["kade", "delta", "polder"], "batch": ["b1", "b2", "b3", "b4"]},
     "amount_minor", ["queued", "booked", "refused"]),
    ("job", "settlement-worker", {"queue": ["slow", "fast", "night"], "worker": ["wk-1", "wk-2", "wk-3"]}, "attempts",
     ["waiting", "running", "failed", "done"]),
    ("mail", "settlement-worker", {"template": ["receipt", "remind", "refund"], "language": ["nl", "en", "fr"]},
     "size_kb", ["ready", "sent", "bounced"]),
    ("entry", "ledger-service", {"account": ["cash", "fees", "merchant", "float"], "shop": ["garden", "books", "cycles"]},
     "amount_minor", ["posted", "reversed", "pending"]),
    ("statement", "ledger-service", {"merchant": ["pantry", "studio", "outdoor"], "month": ["jan", "feb", "mar", "apr"]},
     "lines_count", ["draft", "final", "sent"]),
    ("hold", "ledger-service", {"reason": ["limit", "check", "dispute"], "team": ["duty", "finance", "support"]},
     "days_open", ["open", "released", "expired"]),
    ("claim", "ledger-service", {"kind": ["damage", "delay", "loss"], "carrier": ["snelvoet", "kustpost", "bezorgbij"]},
     "value_minor", ["new", "accepted", "rejected"]),
)
SHAPES = ("summary", "parse", "bands", "pick")
MEASURES = ("count", "sum", "max", "min")
BANDS = (("small", "medium", "large"), ("low", "middle", "high"), ("light", "normal", "heavy"), ("a", "b", "c"))


def rows_for(stream, domain, amount_to=5000, size=14):
    """Records of a domain with ids in a scrambled order and some amounts that tie."""
    noun, _, groups, amount, states = domain
    ids = ["%s-%03d" % (noun, n) for n in range(1, size + 1)]
    rows = []
    pool = [stream.between(0, amount_to) for _ in range(6)]
    for _ in range(size):
        row = {"id": ids.pop(stream.between(0, len(ids) - 1))}
        for key, values in sorted(groups.items()):
            row[key] = stream.pick(values[:3])
        row[amount] = stream.pick(pool) if stream.chance(0.6) else stream.between(0, amount_to)
        row["state"] = stream.pick(states)
        rows.append(row)
    return rows


# -- what the text asks ------------------------------------------------------------------------------

def _kept(spec, rows):
    mode, value = spec["filter"]
    amount = spec["amount"]
    if mode == "not":
        return [r for r in rows if r["state"] != value]
    if mode == "is":
        return [r for r in rows if r["state"] == value]
    return [r for r in rows if r[amount] >= value]


def expected(spec, given):
    """What the function of the spec returns for one input, by the words of the text."""
    shape = spec["shape"]
    if shape == "summary":
        found = {}
        for row in _kept(spec, given):
            found.setdefault(row[spec["group"]], []).append(row[spec["amount"]])
        take = {"count": len, "sum": sum, "max": max, "min": min}[spec["measure"]]
        pairs = [(key, take(values)) for key, values in found.items()]
        if spec["order"] == "key":
            return sorted(pairs)
        return sorted(pairs, key=lambda p: (-p[1], p[0]))
    if shape == "parse":
        parts = given.split(spec["sep"])
        if len(parts) != len(spec["fields"]):
            return None
        row = dict(zip(spec["fields"], parts))
        number = row[spec["amount"]]
        if not number.isdigit() or int(number) < spec["least"]:
            return None
        if row["state"] not in spec["states"] or not row["id"].startswith(spec["prefix"]):
            return None
        row[spec["amount"]] = int(number)
        return row
    if shape == "bands":
        low, high = spec["edges"]
        names = spec["names"]
        found = {name: 0 for name in names}
        for row in _kept(spec, given):
            value = row[spec["amount"]]
            top = value >= high if spec["inclusive"] == "upper" else value > high
            mid = value >= low if spec["inclusive"] == "upper" else value > low
            found[names[2] if top else names[1] if mid else names[0]] += 1
        return found
    best = {}
    for row in _kept(spec, given):
        key = row[spec["group"]]
        value = row[spec["amount"]] if spec["keep"] == "largest" else -row[spec["amount"]]
        held = best.get(key)
        if held is None or value > held[0] or (value == held[0] and (row["id"] < held[1]) == (spec["tie"] == "lowest")):
            best[key] = (value, row["id"])
    return [best[key][1] for key in sorted(best)]


# -- the reference solution ----------------------------------------------------------------------------

def _condition(spec):
    mode, value = spec["filter"]
    if mode == "not":
        return "row[\"state\"] != %r" % value
    if mode == "is":
        return "row[\"state\"] == %r" % value
    return "row[%r] >= %d" % (spec["amount"], value)


def reference(spec):
    """The text of the module of the reference solution."""
    shape = spec["shape"]
    lines = ['"""%s"""' % spec["title"], "", ""]
    if shape == "summary":
        sort = "found.items()" if spec["order"] == "key" else "found.items(), key=lambda pair: (-pair[1], pair[0])"
        add = {"count": "found[key] = found.get(key, 0) + 1", "sum": "found[key] = found.get(key, 0) + value",
               "max": "found[key] = value if key not in found else max(found[key], value)",
               "min": "found[key] = value if key not in found else min(found[key], value)"}[spec["measure"]]
        lines += ["def summary(rows):", "    found = {}", "    for row in rows:", "        if %s:" % _condition(spec),
                  "            key, value = row[%r], row[%r]" % (spec["group"], spec["amount"]), "            " + add,
                  "    return sorted(%s)" % sort]
    elif shape == "parse":
        lines += ["def parse(line):", "    parts = line.split(%r)" % spec["sep"],
                  "    if len(parts) != %d:" % len(spec["fields"]), "        return None",
                  "    row = dict(zip(%r, parts))" % (tuple(spec["fields"]),),
                  "    number = row[%r]" % spec["amount"],
                  "    if not number.isdigit() or int(number) < %d:" % spec["least"], "        return None",
                  "    if row[\"state\"] not in %r or not row[\"id\"].startswith(%r):" % (tuple(spec["states"]),
                                                                                     spec["prefix"]),
                  "        return None", "    row[%r] = int(number)" % spec["amount"], "    return row"]
    elif shape == "bands":
        sign = ">=" if spec["inclusive"] == "upper" else ">"
        low, high = spec["edges"]
        names = spec["names"]
        lines += ["def bands(rows):", "    found = {%s}" % ", ".join("%r: 0" % n for n in names), "    for row in rows:",
                  "        if %s:" % _condition(spec), "            value = row[%r]" % spec["amount"],
                  "            if value %s %d:" % (sign, high), "                found[%r] += 1" % names[2],
                  "            elif value %s %d:" % (sign, low), "                found[%r] += 1" % names[1],
                  "            else:", "                found[%r] += 1" % names[0], "    return found"]
    else:
        amount, tie = spec["amount"], spec["tie"]
        first = "-row[%r]" % amount if spec["keep"] == "largest" else "row[%r]" % amount
        order = "row[\"id\"]" if tie == "lowest" else "[-ord(c) for c in row[\"id\"]]"
        lines += ["def pick(rows):", "    best = {}",
                  "    for row in sorted((r for r in rows if %s), key=lambda row: (%s, %s)):"
                  % (_condition(spec).replace("row[", "r["), first, order),
                  "        best.setdefault(row[%r], row[\"id\"])" % spec["group"],
                  "    return [best[key] for key in sorted(best)]"]
    return "\n".join(lines) + "\n"


def wrongs(spec):
    """{name: the reference with one rule read wrong}; every one differs from it in what it returns."""
    changed = dict(spec)
    shape = spec["shape"]
    if shape == "summary":
        changed["measure"] = {"count": "sum", "sum": "count", "max": "min", "min": "max"}[spec["measure"]]
        other = dict(spec, order="value" if spec["order"] == "key" else "key")
        return {"other-measure": changed, "other-order": other}
    if shape == "parse":
        changed["least"] = spec["least"] + 1
        return {"one-too-strict": changed, "any-state": dict(spec, states=spec["states"] + ["any"])}
    if shape == "bands":
        changed["inclusive"] = "lower" if spec["inclusive"] == "upper" else "upper"
        return {"edge-on-the-other-side": changed}
    changed["tie"] = "highest" if spec["tie"] == "lowest" else "lowest"
    return {"tie-the-other-way": changed, "keeps-the-other-end": dict(
        spec, keep="smallest" if spec["keep"] == "largest" else "largest")}


# -- the spec and its text -----------------------------------------------------------------------------

def _filter(stream, amount, states, modes=("not", "is", "atleast")):
    mode = stream.pick(modes)
    if mode == "atleast":
        return [mode, stream.pick((100, 250, 500, 750, 1000, 1500, 2000))]
    return [mode, stream.pick(states)]


def _draw(stream, shape, domain):
    noun, repo, groups, amount, states = domain
    spec = {"shape": shape, "noun": noun, "repo": repo, "amount": amount}
    if shape == "summary":
        spec.update(group=stream.pick(sorted(groups)), measure=stream.pick(MEASURES), filter=_filter(stream, amount, states),
                    order=stream.pick(("key", "value")))
    elif shape == "parse":
        keys = ["id", sorted(groups)[0], amount, "state"]
        spec.update(sep=stream.pick((";", "|", ",", "\t")),
                    fields=[keys.pop(stream.between(0, len(keys) - 1)) for _ in range(4)],
                    least=stream.pick((0, 1, 10, 50, 100)), states=sorted(stream.sample(states, len(states) - 1)),
                    prefix=noun[:stream.between(2, 4)] + "-")
    elif shape == "bands":
        low = stream.pick((200, 500, 800, 1000, 1500))
        spec.update(edges=[low, low + stream.pick((300, 1000, 2000, 2500))], names=list(stream.pick(BANDS)),
                    inclusive=stream.pick(("upper", "lower")),
                    filter=_filter(stream, amount, states, ("not", "is")))  # a floor would empty the low band
    else:
        spec.update(group=stream.pick(sorted(groups)), keep=stream.pick(("largest", "smallest")),
                    tie=stream.pick(("lowest", "highest")), filter=_filter(stream, amount, states))
    return spec


def _words(spec):
    """The text of the ticket, without the line about the changelog."""
    noun, amount = spec["noun"], spec["amount"]
    if spec.get("filter"):
        mode, value = spec["filter"]
        only = {"not": "Leave out every %s whose `state` is `%s`." % (noun, value),
                "is": "Look only at the %ss whose `state` is `%s`." % (noun, value),
                "atleast": "Look only at the %ss with a `%s` of %s or more." % (noun, amount, value)}[mode]
    shape = spec["shape"]
    if shape == "summary":
        what = {"count": "how many there are", "sum": "the total of their `%s`" % amount,
                "max": "the largest `%s`" % amount, "min": "the smallest `%s`" % amount}[spec["measure"]]
        order = ("by the value of `%s`, alphabetically" % spec["group"] if spec["order"] == "key" else
                 "by the number, largest first, and equal numbers by the value of `%s`, alphabetically" % spec["group"])
        return ("`summary(rows)` takes a list of dicts, one per %s, each with `id`, `%s`, `%s` and `state`. %s For each "
                "value of `%s` that is left it gives %s. It returns a list of (value, number) pairs ordered %s. An empty "
                "list gives an empty list." % (noun, spec["group"], amount, only, spec["group"], what, order))
    if shape == "parse":
        shown = {";": "a semicolon", "|": "a vertical bar", ",": "a comma", "\t": "a tab"}[spec["sep"]]
        return ("`parse(line)` reads one %s from a line of exactly %d values separated by %s, in this order: %s. It returns "
                "a dict with those names, `%s` as an int and the others as they stand. It returns None when the number of "
                "values differs, when `%s` is not written with digits only or is below %d, when `state` is not one of %s, "
                "or when `id` does not start with `%s`." % (noun, len(spec["fields"]), shown,
                                                            ", ".join("`%s`" % f for f in spec["fields"]), amount, amount,
                                                            spec["least"], ", ".join("`%s`" % s for s in spec["states"]),
                                                            spec["prefix"]))
    if shape == "bands":
        low, high = spec["edges"]
        names = spec["names"]
        how = ("`%s` below %d, `%s` from %d up to but not including %d, `%s` from %d up" % (
            names[0], low, names[1], low, high, names[2], high) if spec["inclusive"] == "upper" else
            "`%s` up to and including %d, `%s` above %d up to and including %d, `%s` above %d" % (
                names[0], low, names[1], low, high, names[2], high))
        return ("`bands(rows)` takes a list of dicts, one per %s, each with `id`, `%s` and `state`. %s It sorts the rest "
                "into three bands by `%s`: %s. It returns a dict with how many fall in each of the three, a band with none "
                "as 0." % (noun, amount, only, amount, how))
    return ("`pick(rows)` takes a list of dicts, one per %s, each with `id`, `%s`, `%s` and `state`. %s For each value of "
            "`%s` it keeps the one %s with the %s `%s`; where several have the same, the one with the %s `id` in "
            "alphabetical order. It returns their ids, ordered by the value of `%s`. An empty list gives an empty list."
            % (noun, spec["group"], amount, only, spec["group"], noun, spec["keep"], amount, spec["tie"], spec["group"]))


TITLES = {"summary": "Numbers per group for the %s overview", "parse": "Read a %s line", "bands": "Band the %ss",
          "pick": "One %s per group"}
CALLS = {"summary": "summary", "parse": "parse", "bands": "bands", "pick": "pick"}


def inputs(stream, spec, domain):
    """The values the hidden test calls the function with."""
    if spec["shape"] != "parse":
        return [rows_for(stream, domain), rows_for(stream, domain, 3000, 9), _edges(spec, domain)]
    noun, _, groups, amount, states = domain
    good = {"id": spec["prefix"] + "17", sorted(groups)[0]: groups[sorted(groups)[0]][0], amount: str(spec["least"] + 25),
            "state": spec["states"][0]}

    def line(**change):
        row = dict(good, **change)
        return spec["sep"].join(row[name] for name in spec["fields"])

    outside = [s for s in states if s not in spec["states"]] + ["any"]
    found = [line(), line(**{amount: str(spec["least"])}), line(**{amount: "12a"}), line(state=outside[0]),
             line(state="any"), line(id="zz-1"), line() + spec["sep"] + "x", line(**{amount: ""}), ""]
    if spec["least"] > 0:
        found.append(line(**{amount: str(spec["least"] - 1)}))
    return found


def _edges(spec, domain):
    """Rows that sit on every edge the text draws: the filter value, both band edges, a tie in each group."""
    noun, _, groups, amount, states = domain
    values = [0, 1]
    if spec.get("filter") and spec["filter"][0] == "atleast":
        values += [spec["filter"][1] - 1, spec["filter"][1], spec["filter"][1] + 1]
    for edge in spec.get("edges", []):
        values += [edge - 1, edge, edge + 1]
    state = states[0] if not spec.get("filter") or spec["filter"][0] == "atleast" else spec["filter"][1]
    if spec.get("filter") and spec["filter"][0] == "not":
        state = [s for s in states if s != spec["filter"][1]][0]
    rows = []
    for index, value in enumerate(values + [700, 700, 700]):
        row = {"id": "%s-%03d" % (noun, 900 - index), amount: value, "state": state}
        for key, options in sorted(groups.items()):
            row[key] = options[0]
        rows.append(row)
    for row in (dict(rows[-1], id="%s-950" % noun, state=[s for s in states if s != state][0]),
                dict(rows[-1], id="%s-100" % noun, state=state)):
        for key, options in sorted(groups.items()):
            row[key] = options[1]
        rows.append(row)
    return rows


def make(stream, ident, shape, used):
    """One spec that no item in used has: {shape, noun, repo, module, call, title, text, inputs, ...}."""
    while True:
        domain = stream.pick(DOMAINS)
        spec = _draw(stream, shape, domain)
        key = json.dumps(spec, sort_keys=True)
        if key in used:
            continue
        given = inputs(stream, spec, domain)
        # a near miss that the values do not tell apart would pass the hidden test
        if not all(any(expected(spec, one) != expected(other, one) for one in given) for other in wrongs(spec).values()):
            continue
        used.add(key)
        break
    module = "%s_%s_%s" % (ident.lower(), spec["noun"], shape)
    spec.update(module=module, call=CALLS[shape], title=TITLES[shape] % spec["noun"], inputs=given)
    spec["text"] = ("A small piece for the %(noun)s overview: add a module `%(package)s/tools/%(module)s.py` with one "
                    "function.\n\n%(words)s\n\nAdd the usual line to the changelog."
                    % {"noun": spec["noun"], "package": REPOS[spec["repo"]], "module": module, "words": _words(spec)})
    return spec


def hidden_test(spec):
    package = REPOS[spec["repo"]]
    cases = [(one, expected(spec, one)) for one in spec["inputs"]]
    plain = {"summary": "[tuple(pair) for pair in got]", "pick": "list(got)"}.get(spec["shape"], "got")
    return "\n".join([
        "import copy", "import unittest", "", "import helpers", "", "CASES = %r" % (cases,), "", "",
        "class Tool(unittest.TestCase):",
        "    def test_f_result(self):",
        "        from %s.tools.%s import %s" % (package, spec["module"], spec["call"]),
        "        for given, wanted in CASES:",
        "            got = %s(copy.deepcopy(given))" % spec["call"],
        "            self.assertEqual(%s, wanted, given)" % plain, "",
        "    def test_r_changelog(self):",
        "        self.assertTrue(helpers.changelog_has_item(%r))" % spec["repo"], ""])


def patch(spec, code):
    """A patch that adds the module with that code."""
    path = "%s/tools/%s.py" % (REPOS[spec["repo"]], spec["module"])
    lines = code.rstrip("\n").split("\n")
    return ("diff --git a/%s b/%s\nnew file mode 100644\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1,%d @@\n%s\n"
            % (path, path, path, len(lines), "\n".join("+" + line for line in lines)))
