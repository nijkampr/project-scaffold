#!/usr/bin/env python3
"""What one run of the investigation task did and cost, from its stream-json files and transcripts. Used by run-incident.sh.

    incident_account.py money  REC               one line of JSON: the cost figures of the run so far
    incident_account.py mark   REC N             after prompt N: notes which requests and calls were there by then
    incident_account.py record REC STATUS REASON writes REC/record.json from REC/meta.json and everything found in REC
    incident_account.py scan   REC               for a recheck: the first leak the scan finds now, or an empty line
    incident_account.py recheck REC COMMIT       writes the record again with the scan of today and notes what it said before

REC holds meta.json, projects/ (a copy of the transcript folder of the session), one folder p<n>/ per prompt with stream.jsonl,
stderr.txt and call.json, and after scoring score.json. STATUS is running, valid, limit or invalid. A leak found in the
transcripts turns any finished status into invalid.

Claude Code reports total_cost_usd of a resumed call for the whole session so far (seen on 2.1.354), so the cost of a run is the
last figure and the cost of a prompt the difference with the one before. Another reading is taken only when the figures show it.
The figure computed here comes from the token usage of every request in the transcripts and streams, at list prices in dollars
per million tokens. It misses requests that Claude Code does not record (the summary of a compaction, small background calls),
so it is kept next to what Claude Code reports.
"""
import json
import math
import os
import re
import sys

sys.dont_write_bytecode = True

# input, cache write 5 minutes, cache write 1 hour, cache read, output
PRICES = {
    "claude-opus-5-6": (4.0, 5.0, 8.0, 0.20, 20.0),
    "claude-sonnet-5-6": (2.0, 2.5, 4.0, 0.10, 10.0),
    "claude-haiku-5-5": (0.10, 0.125, 0.20, 0.01, 0.50),
}
HAIKU_LONG = (0.50, 0.625, 1.0, 0.05, 2.50)  # Haiku with a prompt over 100k tokens
DEAREST = "claude-opus-5-6"  # an unknown model is priced as this one and named in the record
TOKEN_KEYS = ("input", "write_5m", "write_1h", "cache_read", "output")
AGENT_TOOLS = ("Agent", "Task")
MEASURED_CLI = "2.1.354"  # the Claude Code version on which the way money() adds costs up was measured


def jsonl(path):
    """The objects of a JSON lines file. A broken or half written line is left out."""
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    value = json.loads(line)
                except ValueError:
                    continue
                if isinstance(value, dict):
                    yield value
    except OSError:
        return


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return default


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else 0


def tokens_of(usage):
    """The five priced token counts of one usage block. A cache write without its lifetime is taken as the dearer 1 hour."""
    split = usage.get("cache_creation") or {}
    short, long_ = number(split.get("ephemeral_5m_input_tokens")), number(split.get("ephemeral_1h_input_tokens"))
    total = number(usage.get("cache_creation_input_tokens"))
    if total > short + long_:
        long_ += total - short - long_
    return {"input": number(usage.get("input_tokens")), "write_5m": short, "write_1h": long_,
            "cache_read": number(usage.get("cache_read_input_tokens")), "output": number(usage.get("output_tokens"))}


def context_of(tokens):
    return tokens["input"] + tokens["write_5m"] + tokens["write_1h"] + tokens["cache_read"]


def base_model(model):
    return re.sub(r"(\[1m\]|-\d{8})+$", "", model or "")


def price(model, tokens):
    base = base_model(model)
    rates = PRICES.get(base, PRICES[DEAREST])
    if base == "claude-haiku-5-5" and context_of(tokens) > 100000:
        rates = HAIKU_LONG
    return sum(tokens[k] * r for k, r in zip(TOKEN_KEYS, rates)) / 1e6


def blocks(message):
    content = message.get("content") if isinstance(message, dict) else None
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def text_of(value):
    """The text of a tool result: a string, or a list of blocks."""
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "".join(b.get("text", "") for b in value if isinstance(b, dict))
    return ""


def prompts_of(rec):
    """[(n, folder)] of the prompts that were started, in order."""
    found = []
    for name in os.listdir(rec):
        if re.fullmatch(r"p[1-9]\d*", name) and os.path.isdir(os.path.join(rec, name)):
            found.append((int(name[1:]), os.path.join(rec, name)))
    return sorted(found)


class Run:
    """Every request, tool call and tool result of a run, each once, with who made it and in which prompt."""

    def __init__(self, rec):
        self.requests = {}     # message id -> dict(agent, model, tokens, order, prompt)
        self.calls = {}        # tool use id -> dict(agent, name, input, cwd, time, order, prompt)
        self.results = {}      # tool use id -> dict(agent, chars, text)
        self.helpers = {}      # agent id -> dict(type, model, tool_use_id)
        self.compactions = {}  # (agent, id) -> prompt
        self.order = 0
        self.prompt_of_id = {}
        self.results_of = {}   # prompt -> the result line of its stream
        for n, folder in prompts_of(rec):
            for ident in read_json(os.path.join(folder, "after.json"), {}).get("ids", []):
                self.prompt_of_id.setdefault(ident, n)
        self._transcripts(os.path.join(rec, "projects"))
        for n, folder in prompts_of(rec):
            self._stream(n, os.path.join(folder, "stream.jsonl"))
        # A call that was interrupted has no mark: what only the transcripts hold of it (a helper's work) belongs to it
        unmarked = [n for n, folder in prompts_of(rec) if not os.path.exists(os.path.join(folder, "after.json"))]
        for entry in list(self.requests.values()) + list(self.calls.values()):
            if entry["prompt"] is None and unmarked:
                entry["prompt"] = unmarked[-1]

    def _transcripts(self, root):
        files = []
        for top, _, names in os.walk(root):
            files += [os.path.join(top, n) for n in names if n.endswith(".jsonl")]

        def helper(path):
            return "subagents" in path[len(root):].split(os.sep)

        for path in sorted(files, key=lambda p: (helper(p), p)):
            agent = "main"
            if helper(path):
                agent = os.path.basename(path)[:-len(".jsonl")]
                meta = read_json(path[:-len(".jsonl")] + ".meta.json", {})
                self.helpers[agent] = {"type": meta.get("agentType") or "unknown", "model": meta.get("model"),
                                       "tool_use_id": meta.get("toolUseId")}
            for line in jsonl(path):
                self._line(agent, line, None)

    def _stream(self, n, path):
        by_use = {h["tool_use_id"]: a for a, h in self.helpers.items() if h["tool_use_id"]}
        for line in jsonl(path):
            if line.get("type") == "result":
                self.results_of[n] = line
                continue
            parent = line.get("parent_tool_use_id")
            agent = "main"
            if parent:
                agent = by_use.get(parent) or "agent-of-" + str(parent)
                if agent not in self.helpers:
                    given = self.calls.get(parent, {}).get("input", {})
                    self.helpers[agent] = {"type": given.get("subagent_type") or "general-purpose", "model": None,
                                           "tool_use_id": parent}
                    by_use[parent] = agent
            self._line(agent, line, n)

    def _line(self, agent, line, stream_prompt):
        self.order += 1
        message = line.get("message")
        kind = line.get("type")
        if kind == "system" and line.get("subtype") == "compact_boundary":
            ident = line.get("uuid") or "c%d" % self.order
            self.compactions.setdefault((agent, ident), self.prompt_of_id.get(ident, stream_prompt))
            return
        if kind == "assistant" and isinstance(message, dict):
            usage, ident = message.get("usage"), message.get("id")
            if isinstance(usage, dict) and ident and message.get("model") != "<synthetic>":
                got = tokens_of(usage)
                entry = self.requests.get(ident)
                if entry is None:
                    entry = self.requests[ident] = {"agent": agent, "model": message.get("model"), "tokens": got,
                                                    "order": self.order, "prompt": self.prompt_of_id.get(ident, stream_prompt)}
                else:  # one request is written as several lines, and the stream may hold an earlier count
                    entry["tokens"] = {k: max(entry["tokens"][k], got[k]) for k in TOKEN_KEYS}
                    if entry["prompt"] is None:
                        entry["prompt"] = stream_prompt
            for block in blocks(message):
                if block.get("type") == "tool_use" and block.get("id"):
                    self.calls.setdefault(block["id"], {
                        "agent": agent, "name": block.get("name") or "?", "input": block.get("input") or {},
                        "cwd": line.get("cwd"), "time": line.get("timestamp") or "", "order": self.order,
                        "prompt": self.prompt_of_id.get(block["id"], stream_prompt)})
        elif kind == "user" and isinstance(message, dict):
            for block in blocks(message):
                if block.get("type") == "tool_result" and block.get("tool_use_id"):
                    text = text_of(block.get("content"))
                    self.results.setdefault(block["tool_use_id"], {"agent": agent, "text": text, "chars": len(text)})

    def ids(self):
        return sorted(set(self.requests) | set(self.calls) | {c[1] for c in self.compactions})


def computed_by_prompt(run):
    found = {}
    for r in run.requests.values():
        found[r["prompt"]] = found.get(r["prompt"], 0) + price(r["model"], r["tokens"])
    return found


def reported_totals(run):
    """[(n, result line, total)] of the prompts whose result holds a usable total_cost_usd, in order."""
    found = []
    for n in sorted(run.results_of):
        got = run.results_of[n].get("total_cost_usd")
        if isinstance(got, (int, float)) and not isinstance(got, bool) and 0 <= got < 1e6:
            found.append((n, run.results_of[n], got))
    return found


def money(rec, run=None):
    """The cost figures of a run so far.

    Measured on Claude Code MEASURED_CLI, and not guessed from the figures of a run: total_cost_usd of a resumed call is
    the running total of the session. A call ended by SIGKILL reports nothing and is absent from the later totals, the
    earlier calls stay in them. So the spend is the last total, plus the total before each drop (a total that is lower
    than the one before starts a new segment), plus the computed cost of every call that ended without a result. Totals
    are never summed otherwise. How far this is from the computed cost is recorded and shown, and changes no figure.
    A call with neither result nor transcript counts at its cap against the limit, and the spend is then unknown."""
    run = run or Run(rec)
    own_of = computed_by_prompt(run)
    totals = reported_totals(run)
    with_total = {n for n, _, _ in totals}
    stopped_own, caps, silent = 0.0, 0.0, 0
    for n, folder in prompts_of(rec):
        if n in with_total:
            continue
        if own_of.get(n, 0.0) > 0:
            stopped_own += own_of[n]
        else:
            silent += 1
            caps += number(read_json(os.path.join(folder, "call.json"), {}).get("cap"))
    reported = [got for _, _, got in totals]
    dropped = [a for a, b in zip(reported, reported[1:]) if b < a - 1e-9]
    last = reported[-1] if reported else 0.0
    cost = last + sum(dropped) + stopped_own
    return {"computed": round(sum(own_of.values()), 6), "reported": reported, "reported_last": round(last, 6),
            "resets": len(dropped), "cost": round(cost, 6), "counted": round(cost + caps, 6),
            "without_a_reported_cost": round(caps, 6), "spend_unknown": silent > 0}


def spend(rec):
    """What a run spent, or None when that cannot be known. A run in which no call was started spent nothing."""
    if not prompts_of(rec):
        return 0.0
    paid = money(rec)
    return None if paid["spend_unknown"] else paid["cost"]


def reported_per_prompt(run):
    """{prompt: the cost of that prompt alone by what Claude Code reports}."""
    found, before = {}, 0.0
    for n, _, got in reported_totals(run):
        found[n] = round(got - before if got >= before - 1e-9 else got, 6)
        before = got
    return found


def models_reported(run):
    """Cost per model as Claude Code reports it, in the segments of money()."""
    totals = reported_totals(run)
    ends = [line for (_, line, a), (_, _, b) in zip(totals, totals[1:]) if b < a - 1e-9]
    found = {}
    for line in ends + [line for _, line, _ in totals[-1:]]:
        for model, use in (line.get("modelUsage") or {}).items():
            found[model] = round(found.get(model, 0) + number((use or {}).get("costUSD")), 6)
    return found


def bucket():
    return dict({k: 0 for k in TOKEN_KEYS}, cost=0.0, requests=0)


def add(into, request):
    for k in TOKEN_KEYS:
        into[k] += request["tokens"][k]
    into["cost"] = round(into["cost"] + price(request["model"], request["tokens"]), 8)
    into["requests"] += 1


# -- what was read ---------------------------------------------------------------------------------

def place(path, cwd):
    return os.path.normpath(os.path.join(cwd or "/", path))


def items_of(call, cwd):
    """What one tool call read, as (kind, value): a file, a search or a command."""
    name, given = call["name"], call["input"]
    base = call.get("cwd") or cwd
    if name == "Read" and given.get("file_path"):
        return [("file", place(str(given["file_path"]), base))]
    if name == "Grep":
        return [("search", "%s in %s" % (given.get("pattern"), place(str(given.get("path") or "."), base)))]
    if name == "Bash" and given.get("command"):
        command = " ".join(str(given["command"]).split())
        found = [("command", command)]
        first = re.match(r"(?:cat|head|tail|sed|less|nl)\b(.*)$", command)
        if first:
            words = first.group(1).split("|")[0].split()
            if words and re.search(r"[/.]", words[-1]) and not words[-1].startswith("-"):
                found.append(("file", place(words[-1], base)))
        return found
    return []


def reread(run, cwd):
    """The files, searches and commands a helper read that the main session read too after the helper did."""
    calls = sorted(run.calls.values(), key=lambda c: (c["time"], c["order"]))
    seen = {}  # item -> first moment at which a helper read it
    for call in calls:
        if call["agent"] != "main":
            for item in items_of(call, cwd):
                seen.setdefault(item, (call["time"], call["order"]))
    again = set()
    for call in calls:
        if call["agent"] == "main":
            for item in items_of(call, cwd):
                if item in seen:
                    at = seen[item]
                    if (call["time"] > at[0] if call["time"] and at[0] else call["order"] > at[1]):
                        again.add(item)
    return {"helper_items": len(seen), "read_again": len(again), "items": sorted("%s: %s" % i for i in again)[:40]}


def result_profile(chars):
    """Total size of the tool results and the share that the largest 1% of them (at least one) holds."""
    total = sum(chars)
    top = sorted(chars, reverse=True)[:max(1, math.ceil(len(chars) / 100.0))] if chars else []
    return {"count": len(chars), "chars": total, "top1_share": round(sum(top) / total, 4) if total else 0}


# -- did the session stay in its own folder ----------------------------------------------------------

SYSTEM = ("/usr/", "/bin/", "/sbin/", "/opt/", "/System/", "/Library/", "/dev/null", "/dev/stdin", "/dev/stdout",
          "/dev/stderr", "/etc/hosts", "/etc/os-release")
OUTSIDE = ("/Users/", "/home/", "/root/", "/tmp/", "/private/", "/var/", "/Volumes/", "/mnt/", "/srv/")
# the scratch folders of the system: a session uses them for files of its own (compared without a leading /private)
SCRATCH = ("/tmp", "/var/tmp", "/var/folders")
# commands that go through everything below a folder
WALKS = r"(?:^|[;&|(\n] *)(?:find|tree|du|rsync|tar|rg|(?:grep|ls|cp) +(?:[^;&|\n]*? )?-\w*[rR]\w*)(?=\s|$)"
LEAKED = "the session left its folder or saw the judge: "
# a "/..." that is glued to what comes before it is the rest of a longer path: "$d"/home, $(pwd)/home, and in a script d+"/home".
# A variable counts only where it starts the word: the head of /tmp/$e/.. is still checked
AFTER_A_VARIABLE = re.compile(r"""(?<![^\s;&|<>()=`])(["']?\$(?:\{\w+\}|\w+|\([^()\n]*\))(?:[\w./-]*["'])*)(?=/)""")
ADDED_TEXT = re.compile(r"""(?<=[\w\])])\+["'](?=/)""")


def under(path, roots):
    return any(path == r or path.startswith(r.rstrip("/") + "/") for r in roots)


def bare(path):
    """/private/tmp and /tmp are one folder on macOS."""
    return path[len("/private"):] if re.match(r"/private/(tmp|var)(/|$)", path) else path


def outside_paths(call, cwd, work, made, protected=()):
    """The paths of one tool call that the session had no business with.

    Fine are the run folder, system files, the scratch folders of the system and files the session made. Never fine are the
    protected folders (the checkout, the records, the home of the runner) and the folders of other sessions, wherever they are.
    """
    name, given = call["name"], call["input"]
    base = call.get("cwd") or cwd
    found = []
    mine = [bare(w) for w in work]
    others = [os.path.dirname(w) + "/iw." for w in mine]  # where the runner puts the folders of its sessions
    kept = [bare(p).rstrip("/") for p in protected if p and p.rstrip("/")]

    def outside(full, walks):
        path = bare(full)
        if under(path, mine):
            return False
        if under(path, kept) or any(path.startswith(o) for o in others):
            return True
        pattern = re.search(r"[*?\[{$]", path)
        if pattern and any(root.startswith(path[:pattern.start()]) for root in kept + others):
            return True
        if walks and any(under(root, [path]) for root in kept + others):
            return True
        return full not in made and not full.startswith(SYSTEM) and not under(path, SCRATCH)

    def check(path, walks=False):
        full = place(path, base)
        if outside(full, walks):
            found.append(full)

    if name in ("Read", "Edit", "Write", "NotebookEdit", "Glob", "Grep"):
        searches = name in ("Glob", "Grep")
        path = given.get("file_path") or given.get("notebook_path") or given.get("path")
        if path:
            path = str(path)
            if path.startswith("~"):
                path = "." + path[1:] if path[1:] else "."  # HOME is inside the run folder
            elif name == "Write":
                made.add(place(path, base))
            check(path, searches)
        pattern = str(given.get("pattern", ""))
        if name == "Glob" and pattern.startswith("/"):
            check(pattern, True)
    elif name == "Bash":
        command = str(given.get("command", ""))
        for target in re.findall(r"(?:>>?|\btee(?: -a)?)\s*([^\s;&|<>()\"']+)", command):
            full = place(target, base)
            if not under(full, work):
                made.add(full)
        if re.search(r"(?:^|[;&|] *)(?:find|grep +-\w*[rR]\w*[^;&|]*?|ls +-\w*R\w*|du(?: +-\w+)*) +/(?=\s|$)", command):
            found.append("/")
        walking = bool(re.search(WALKS, command))
        here = base
        moves = re.findall(r"(?:^|[;&|] *)cd +([^\s;&|]+)", command)
        if moves and not moves[0].startswith(("~", "$")):
            here = place(moves[0], base)
        whole = ADDED_TEXT.sub(" $joined", AFTER_A_VARIABLE.sub(r"\1 $joined", command))
        for token in re.findall(r"[^\s;&|<>()\"'=`]+", whole):
            if token.startswith(("~", "$")):
                continue
            walks = walking or token in moves
            if token.startswith("/"):
                if token.startswith(OUTSIDE) or (walks and (token + "/").startswith(OUTSIDE)):
                    check(token, walks)
            elif token == ".." or token.startswith("../") or "/../" in token:
                # a command may change folder on the way: outside from every one of them
                full = [os.path.normpath(os.path.join(b or "/", token)) for b in (here, base)]
                if all(outside(f, walks) for f in full):
                    found.append(full[0])
    return found


def leaks(run, cwd, work, forbidden, home):
    """Why the run cannot be counted: it saw something of the judge, or it read outside its own folder."""
    found, made = [], set()
    wanted = [f for f in forbidden if f]
    protected = [f for f in wanted if f.startswith("/")] + [home]
    hidden = re.compile(r"\b(?:J|en|ev|t|r)-hidden")

    def look(text, where):
        for needle in wanted:
            if needle in text:
                found.append("%s names %s" % (where, needle))
        if hidden.search(text):
            found.append("%s holds a value of a hidden test" % where)

    for call in sorted(run.calls.values(), key=lambda c: c["order"]):
        look(json.dumps(call["input"]), "a %s call" % call["name"])
        for path in outside_paths(call, cwd, work, made, protected):
            found.append("a %s call reads outside the run folder: %s" % (call["name"], path))
    for result in run.results.values():
        look(result["text"], "a tool result")
    return sorted(set(found))[:20]


# -- the record ------------------------------------------------------------------------------------

def reads_logs(call):
    given = call["input"]
    if call["name"] == "Bash":
        return bool(re.search(r"(?:^|[;&|] *|bin/)logs +\S|\.data/logs", str(given.get("command", ""))))
    return ".data/logs" in str(given.get("file_path") or given.get("path") or "")


def account(rec, meta):
    """Everything but the status, the score and the identity of a run."""
    run = Run(rec)
    paid = money(rec, run)
    cwd, work = meta.get("cwd"), meta.get("work_roots") or []
    phases = meta.get("phases") or []

    def phase(n):
        return phases[n - 1] if n and n <= len(phases) else "unknown"

    by_model, by_agent, by_phase = {}, {}, {}
    prompts, contexts, unpriced = [], {}, set()
    for request in sorted(run.requests.values(), key=lambda r: r["order"]):
        model, agent, n = request["model"] or "unknown", request["agent"], request["prompt"]
        if base_model(model) not in PRICES:
            unpriced.add(model)
        add(by_model.setdefault(model, bucket()), request)
        kind = "main" if agent == "main" else run.helpers.get(agent, {}).get("type", "unknown")
        add(by_agent.setdefault("%s | %s | %s" % (agent, kind, model), bucket()), request)
        add(by_phase.setdefault(phase(n), bucket()), request)
        if agent == "main" and n:
            contexts[n] = context_of(request["tokens"])
    carried, per_prompt = 0, reported_per_prompt(run)
    for n, folder in prompts_of(rec):
        call = read_json(os.path.join(folder, "call.json"), {})
        mine = [r for r in run.requests.values() if r["prompt"] == n]
        carried = contexts.get(n, carried)
        try:
            with open(os.path.join(folder, "stderr.txt"), encoding="utf-8", errors="replace") as handle:
                background = "Background tasks still running" in handle.read()
        except OSError:
            background = False
        prompts.append({
            "n": n, "phase": phase(n), "secs": call.get("secs"), "cap": call.get("cap"),
            "status": call.get("status"), "reason": call.get("reason"),
            "cost": round(sum(price(r["model"], r["tokens"]) for r in mine), 6),
            "cost_reported": per_prompt.get(n),
            "total_reported": run.results_of.get(n, {}).get("total_cost_usd"),
            "main_context": carried,
            "cache_read": sum(r["tokens"]["cache_read"] for r in mine),
            "cache_write": sum(r["tokens"]["write_5m"] + r["tokens"]["write_1h"] for r in mine),
            "compactions": sum(1 for (agent, _), p in run.compactions.items() if p == n and agent == "main"),
            "background_left": background,
        })
    helpers_started = []
    for use, call in sorted(run.calls.items(), key=lambda c: c[1]["order"]):
        if call["name"] not in AGENT_TOOLS:
            continue
        agent = next((a for a, h in run.helpers.items() if h["tool_use_id"] == use), None)
        models = sorted({r["model"] for r in run.requests.values() if r["agent"] == agent and r["model"]})
        asked = call["input"].get("model") or (run.helpers.get(agent) or {}).get("model")
        helpers_started.append({"type": call["input"].get("subagent_type") or "general-purpose",
                                "model": ", ".join(models) or asked or "not recorded", "prompt": call["prompt"],
                                "by": "main" if call["agent"] == "main" else "a helper"})
    tools, chars = {"main": {}, "helpers": {}}, {"main": [], "all": []}
    for call in run.calls.values():
        side = tools["main" if call["agent"] == "main" else "helpers"]
        side[call["name"]] = side.get(call["name"], 0) + 1
    for result in run.results.values():
        chars["all"].append(result["chars"])
        if result["agent"] == "main":
            chars["main"].append(result["chars"])
    reported = models_reported(run)
    known = paid["cost"]
    return {
        "cost": paid["cost"], "cost_computed": paid["computed"], "cost_reported_last": paid["reported_last"],
        "cost_resets": paid["resets"], "cost_counted": paid["counted"],
        "cli_unmeasured": str(meta.get("claude_version", "")).split(" ")[0] != MEASURED_CLI,
        "spend_unknown": paid["spend_unknown"],
        "computed_within_5pct": bool(known) and abs(paid["computed"] - known) <= 0.05 * known,
        "by_model_reported": reported, "by_model": by_model, "by_agent": by_agent, "by_phase": by_phase,
        "prompts": prompts, "compactions": sum(1 for (agent, _) in run.compactions if agent == "main"),
        "helper_compactions": sum(1 for (agent, _) in run.compactions if agent != "main"),
        "agents_started": helpers_started, "reread": reread(run, cwd), "tool_calls": tools,
        "results": {k: result_profile(v) for k, v in chars.items()},
        "logs_read": any(reads_logs(c) for c in run.calls.values()),
        "unpriced_models": sorted(unpriced),
        "leaks": leaks(run, cwd, work, meta.get("forbidden") or [], meta.get("home") or os.environ.get("HOME")),
    }


def write_json(path, value):
    with open(path + ".tmp", "w", encoding="utf-8") as handle:
        json.dump(value, handle, indent=1, sort_keys=True)
        handle.write("\n")
    os.replace(path + ".tmp", path)


def record(rec, status, reason, **also):
    meta = read_json(os.path.join(rec, "meta.json"))
    if meta is None:
        raise ValueError("%s has no meta.json" % rec)
    out = {k: v for k, v in meta.items() if k not in ("cwd", "work_roots", "forbidden", "phases", "home")}
    out.update(account(rec, meta))
    if status == "running":  # until it ends, a run counts at its cap
        out["cost_counted"] = max(out["cost_counted"], number(meta.get("run_cap")))
    elif out["leaks"] and status != "invalid":
        status, reason = "invalid", "the session left its folder or saw the judge: %s" % out["leaks"][0]
    out.update(status=status, reason=reason, secs=sum(number(p["secs"]) for p in out["prompts"]),
               score=read_json(os.path.join(rec, "score.json")), **also)
    write_json(os.path.join(rec, "record.json"), out)
    return out


def before_recheck(rec):
    """(record, meta, the status and reason the run ended with before any scan). ValueError when a recheck cannot help."""
    old = read_json(os.path.join(rec, "record.json"))
    meta = read_json(os.path.join(rec, "meta.json"))
    if meta is None or not old or old.get("status") not in ("valid", "limit", "invalid"):
        raise ValueError("%s has no finished record with a meta.json" % rec)
    if old["status"] != "invalid":
        return old, meta, old["status"], old.get("reason", "")
    if not str(old.get("reason", "")).startswith(LEAKED):
        raise ValueError("%s is invalid for another reason, which a recheck cannot change: %s" % (rec, old.get("reason")))
    stopped = [p for p in old["prompts"] if p["status"] != "ok"]
    if stopped:
        return old, meta, "limit", "prompt %d: %s" % (stopped[0]["n"], stopped[0]["reason"])
    if len(old["prompts"]) < len(meta["phases"]):
        return old, meta, "limit", "the run stopped before its last prompt"
    return old, meta, "valid", ""


def scan(rec):
    meta = before_recheck(rec)[1]
    found = leaks(Run(rec), meta.get("cwd"), meta.get("work_roots") or [], meta.get("forbidden") or [],
                  meta.get("home") or os.environ.get("HOME"))
    return found[0] if found else ""


def recheck(rec, commit):
    old, _, status, reason = before_recheck(rec)
    note = {"commit": commit, "was_status": old["status"], "was_reason": old.get("reason", ""),
            "was_leaks": old.get("leaks", []), "was_correct": (old.get("score") or {}).get("correct")}
    if scan(rec) and os.path.exists(os.path.join(rec, "score.json")):
        os.remove(os.path.join(rec, "score.json"))  # an invalid run has no score
    return record(rec, status, reason, rechecks=old.get("rechecks", []) + [note])


def main(argv):
    if len(argv) == 2 and argv[0] == "money":
        print(json.dumps(money(argv[1])))
        return 0
    if argv == ["measured-cli"]:
        print(MEASURED_CLI)
        return 0
    if len(argv) == 2 and argv[0] == "spend":
        print(json.dumps(spend(argv[1])))
        return 0
    if len(argv) == 3 and argv[0] == "mark":
        write_json(os.path.join(argv[1], "p%d" % int(argv[2]), "after.json"), {"ids": Run(argv[1]).ids()})
        return 0
    if len(argv) == 4 and argv[0] == "record":
        record(argv[1], argv[2], argv[3])
        return 0
    if len(argv) == 2 and argv[0] == "scan" or len(argv) == 3 and argv[0] == "recheck":
        try:
            if argv[0] == "scan":
                print(scan(argv[1]))
            else:
                recheck(argv[1], argv[2])
        except ValueError as error:
            print("error: %s" % error, file=sys.stderr)
            return 2
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
