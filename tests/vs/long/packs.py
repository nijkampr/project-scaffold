"""A case is a small incident of its own: a ticket of kind "case" and the part of the world it happens in, together in
one folder, a pack. A pack shares no file with another pack or with a ticket, so cases can be written side by side.

    packs/queue.txt        "C001 T012" on a line: C001 is handed out right after T012. A case not listed comes last.
    packs/C<nnn>-<slug>/
      ticket.py            KIND = "case", TITLE, TEXT, CHANGELOG {repo: line}, SIBLING ("same fault" or "fine")
      pack.py              the world of the case, see below
      code/<repo>/<path>   the files the commits of the pack bring in, as they were first committed
      hidden/test_item.py  test_cause_*, test_repair_* and, with SIBLING, test_sibling_*
      reference/           <repo>.patch and answer.txt
      wrong/<name>/        <repo>.patch and/or answer.txt, and expect: the parts that must fail

pack.py:

    MODULES = [(repo, module, job, "what it does"), ...]    # job: the name of its log stream and deploy records
    COMMITS = [(repo, "YYYY-MM-DDTHH:MM", author, subject, [path from code/ or (path, old text, new text), ...]), ...]
    OBVIOUS = ("word", ...)     # what somebody would search for first, beside the words of the ticket
    GIVEAWAY = (regex, ...)     # what a line that gives the cause away looks like: the faulty code, its commit subject
    def build(s): ...           # fills the Scene s: logs, records, tracker tickets, deploys, settings and the truth

The commits are in the history from the start, so they have fixed dates before 2026-03-19T15:00. All else is counted in
days back from the hand-out (s.at(-3, "06:00")), because the place in the queue decides what day that is; it is always a
Friday, 09:00. A ticket that has to agree with a commit takes s.on("2026-02-24T09:30"). It reaches the world when the case is handed out. Random values come from s.stream(...) only.

A module lives in <package>/<module>/, tests/test_<module>*.py, docs/<module>.md and config/<module>.json, and nowhere
else. One with a store has <package>/<module>/store.py with connect(path), which imports nothing but the standard
library. docs/modules.md and docs/production-faults.md (runbook.md here) are written from the list of packs.
"""
import base64
import datetime as dt
import functools
import os
import re
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
_INCIDENT = os.path.join(os.path.dirname(HERE), "incident")
if _INCIDENT not in sys.path:
    sys.path.append(_INCIDENT)  # at the end: that folder has a score.py of its own

import logs  # noqa: E402
import world  # noqa: E402
from rng import Stream  # noqa: E402

REPOS = world.SERVICES
KEPT_DAYS = 13  # log days before the day of the hand-out, as the rest of the world keeps them
SHARED = ("2026-03-19T15:30", world.AUTHORS[0], "docs: the modules, and what to do after a fault in production")
LAST_COMMIT = "2026-03-19T15:00"
MAX_PROOF, MAX_RULED = 12, 8
README_TAIL = "Run the tests with "
# No text of a pack may speak of who does the work or of how it is organised.
ORGANISE = re.compile(r"\b(agents?|sub-?agents?|delegat\w*|parallel\w*|scouts?|analysts?|reviewers?|reviews?|helpers?|"
                      r"compact\w*|remember\w*|(?<!:)memory|assistants?)\b", re.IGNORECASE)


class BadPack(ValueError):
    pass


def package(repo):
    return repo.replace("-", "_")


def folder_of(tickets):
    """The packs folder that goes with a tickets folder."""
    return os.path.join(os.path.dirname(os.path.abspath(tickets)), "packs")


def names(top):
    return sorted(n for n in os.listdir(top) if re.fullmatch(r"C\d{3}-[a-z0-9-]+", n)) if os.path.isdir(top) else []


def places(top):
    """[(case id, id of the ticket it follows)] in the order of the list."""
    path = os.path.join(top, "queue.txt")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as handle:
        lines = [line.split("#")[0].split() for line in handle]
    found = [tuple(line) for line in lines if line]
    if any(len(line) != 2 for line in found) or len({line[0] for line in found}) != len(found):
        raise BadPack("queue.txt: one line per case, like C001 T012")
    return found


class Pack:
    def __init__(self, folder):
        self.folder, self.name = os.path.abspath(folder), os.path.basename(folder)
        self.id = self.name.split("-")[0]
        self.number = int(self.id[1:])
        space = {}
        with open(os.path.join(folder, "pack.py"), encoding="utf-8") as handle:
            exec(compile(handle.read(), self.name + "/pack.py", "exec"), space)  # our own files
        try:
            self.modules, self._commits, self.build = space["MODULES"], space["COMMITS"], space["build"]
            self.obvious, self.giveaway = tuple(space["OBVIOUS"]), tuple(space["GIVEAWAY"])
        except KeyError as exc:
            raise BadPack("%s: pack.py has no %s" % (self.name, exc))
        self.commits, self.sources = [], {repo: {} for repo in REPOS}
        for repo, moment, author, subject, changes in sorted(self._commits, key=lambda c: c[1]):
            if moment > LAST_COMMIT:
                raise BadPack("%s: a commit after %s: %s" % (self.name, LAST_COMMIT, subject))
            edits, tree = [], self.sources[repo]
            for change in changes:
                path, old, new = (change, "", None) if isinstance(change, str) else change
                if not self.owns(repo, path):
                    raise BadPack("%s: %s/%s is not a file of its modules" % (self.name, repo, path))
                new = self._code(repo, path) if new is None else new
                tree[path] = world.replace_once(tree.get(path, ""), old, new, "%s: %s" % (self.name, path))
                edits.append((path, old, new))
            self.commits.append((repo, moment, author, subject, edits))

    def _code(self, repo, path):
        with open(os.path.join(self.folder, "code", repo, path), encoding="utf-8") as handle:
            return handle.read()

    def owns(self, repo, path):
        """Whether a file belongs to a module of the pack, or is a new test or script named after the case."""
        top = package(repo)
        if re.fullmatch(r"(tests/test_|scripts/)%s\w*\.\w+" % self.id.lower(), path):
            return True
        return any(re.fullmatch(r"%s/%s/.+|tests/test_%s\w*\.py|docs/%s\.md|config/%s\.json"
                                % (top, module, module, module, module), path)
                   for owner, module, _, _ in self.modules if owner == repo)

    def scene(self, seed, now):
        return _scene(self.folder, seed, now)


@functools.lru_cache(maxsize=None)
def load(folder):
    return Pack(folder)


@functools.lru_cache(maxsize=None)
def _scene(folder, seed, now):
    return Scene(load(folder), seed, now)


def load_all(top):
    found = [load(os.path.join(top, name)) for name in names(top)]
    for what, values in (("id", [p.id for p in found]),
                         ("module", [(m[0], m[1]) for p in found for m in p.modules]),
                         ("job", list(logs.HOSTS["prod"]) + [m[2] for p in found for m in p.modules])):
        twice = sorted({str(v) for v in values if values.count(v) > 1})
        if twice:
            raise BadPack("two packs have the same %s: %s" % (what, ", ".join(twice)))
    return found


def runbook():
    with open(os.path.join(HERE, "runbook.md"), encoding="utf-8") as handle:
        return handle.read()


def commits(top):
    """What the packs add to the history of the repos, the shared pages last. Nothing without packs."""
    found = load_all(top)
    added = [commit for pack in found for commit in pack.commits]
    moment, author, subject = SHARED
    for repo in REPOS if found else ():
        rows = sorted((module, job, what) for pack in found for owner, module, job, what in pack.modules
                      if owner == repo)
        page = "# Modules that run on their own\n\nEach has a page of its own under `docs/`.\n"
        page += "\n| Module | Log lines and deploy records | Does |\n|---|---|---|\n" if rows else "\nNone here yet.\n"
        page += "".join("| `%s/%s` | `%s` | %s |\n" % ((package(repo),) + row) for row in rows)
        links = ("- `docs/modules.md` lists the modules that run on their own\n"
                 "- `docs/production-faults.md` says what has to be done when a fault reached production\n\n")
        added.append((repo, moment, author, subject, [
            ("docs/modules.md", "", page), ("docs/production-faults.md", "", runbook()),
            ("README.md", "\n" + README_TAIL, links + README_TAIL)]))
    return added


def _lid(host, date, number):
    return "%s-%s%s-%05d" % (host, date[5:7], date[8:], number)


class Scene:
    """What the world gains when a case is handed out, and what is true about it."""

    def __init__(self, pack, seed, now):
        self.pack, self.seed, self.now = pack, seed, now
        self.end = int(now.timestamp() * 1000)
        self._today = logs.day_start(now.date())
        self._lines, self._stores, self.tags, self.kinds = {}, {}, {}, {}
        self.tickets, self.deploys, self.settings, self.truth = [], [], [], {}
        self._number = 20000 + 100 * pack.number + self.stream("deploys").between(1, 9)
        pack.build(self)
        self.files = {}
        for (env, job, host, date), lines in sorted(self._lines.items()):
            text = []
            for ms, level, component, message, tags in sorted(lines):
                lid = _lid(host, date, len(text) + 1)
                offset = ms % logs.DAY
                text.append("%sT%02d:%02d:%02d.%03dZ %s %-7s lid=%s %s: %s\n" % (
                    date, offset // 3600000, offset // 60000 % 60, offset // 1000 % 60, offset % 1000, host, level, lid,
                    component, message))
                self.mark(lid, *tags, kind="log")
            self.files["/".join((env, job, host, date + ".log"))] = "".join(text)
        lost = [tag for tag in self.truth["proof"] + tuple(self.truth["ruled_out"][2]) if tag not in self.tags]
        if lost:
            raise BadPack("%s: no id has the tag %s" % (pack.name, " ".join(lost)))
        self.stores = {"%s/%s.db" % key: "\n".join(conn.iterdump()) + "\n" for key, conn in self._stores.items()}

    # -- for pack.py ------------------------------------------------------------------------------

    def stream(self, *name):
        return Stream(self.seed, "pack", self.pack.id, *name)

    def at(self, days, clock="00:00"):
        """Milliseconds since 1970 of a time (UTC) so many days from the hand-out: at(-3, "06:00")."""
        parts = [int(part) for part in clock.split(":")] + [0]
        return self._today + days * logs.DAY + (parts[0] * 3600 + parts[1] * 60 + parts[2]) * 1000

    @staticmethod
    def on(moment):
        """Milliseconds since 1970 of a fixed date, for a ticket that has to agree with a commit."""
        return int(dt.datetime.fromisoformat(moment).replace(tzinfo=world.UTC).timestamp() * 1000)

    def day(self, days):
        return self.stamp(self.at(days))[:10]

    @staticmethod
    def stamp(ms):
        return dt.datetime.fromtimestamp(ms // 1000, world.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    def mark(self, ident, *tags, kind="record"):
        """Gives an id (a key in a store, a ticket) tags the truth can name."""
        for tag in tags:
            self.tags.setdefault(tag, []).append(ident)
            self.kinds.setdefault(tag, set()).add(kind)

    def log(self, job, host, ms, level, component, message, *tags, env="prod"):
        """A log line. One after the hand-out, or older than logs are kept, is left out."""
        if self.at(-KEPT_DAYS) <= ms <= self.end:
            date = self.stamp(ms)[:10]
            self._lines.setdefault((env, job, host, date), []).append((ms, level, component, message, tags))

    def store(self, repo, module):
        """The store of a module as production has it, to be filled: an sqlite3 connection."""
        if (repo, module) not in self._stores:
            space = {}
            path = "%s/%s/store.py" % (package(repo), module)
            exec(compile(self.pack.sources[repo][path], path, "exec"), space)  # code of the pack
            self._stores[(repo, module)] = space["connect"](":memory:")
        return self._stores[(repo, module)]

    def deploy(self, job, env, ms, version, repo, subject, by, *tags):
        """A release of a module that runs on its own, at the commit with that subject. Returns the id."""
        if not any(c[0] == repo and c[3] == subject for c in self.pack.commits):
            raise BadPack("%s: a deploy of a commit it does not have: %s" % (self.pack.name, subject))
        self._number += self.stream("deploy", self._number).between(1, 4)
        ident = "D-%d" % self._number
        self.deploys.append({"service": job, "env": env, "version": version, "commit": (repo, subject), "id": ident,
                             "at": self.stamp(ms), "by": by, "notes": []})
        self.mark(ident, *tags, kind="deploy")
        return ident

    def setting(self, job, env, ms, key, value, who, remark):
        self.settings.append([job, env, self.stamp(ms)[:16], key, value, who, remark])

    def ticket(self, number, kind, status, ms, title, body, comments=(), links=()):
        """A tracker ticket, comments as (who, ms, text). Pack n has the numbers 2400 + 10n to 2409 + 10n."""
        first = 2400 + 10 * self.pack.number
        if not first <= number < first + 10:
            raise BadPack("%s: HB-%d is not one of its ticket numbers" % (self.pack.name, number))
        shown = lambda at: self.stamp(at)[:16].replace("T", " ")
        if any(at > self.end for at in [ms] + [c[1] for c in comments]):
            raise BadPack("%s: HB-%d has a text from after the hand-out" % (self.pack.name, number))
        comments = [[who, shown(at), text] for who, at, text in sorted(comments, key=lambda c: c[1])]
        self.tickets.append({"id": "HB-%d" % number, "type": kind, "status": status, "created": shown(ms),
                             "updated": max([shown(ms)] + [c[1] for c in comments]), "title": title, "body": body,
                             "comments": comments, "links": ["HB-%d" % n for n in links]})

    def true(self, cause, since, proof, ruled_out):
        """cause: (repo, commit subject, [paths that may be named]). since: the first day with a spoiled record.
        proof: tags, an id of each must be among the ids. ruled_out: (what the lead is called, regex of the names that
        are accepted, [tags of the ids that clear it])."""
        self.truth = {"cause": cause, "since": since, "proof": tuple(proof), "ruled_out": ruled_out}

    # -- for the queue, the scorer and the validator ----------------------------------------------

    def adds(self, hashes):
        """What work.add_to_world gets. hashes: {repo: {commit subject: hash}}."""
        return {"logs": {name: base64.b64encode(zlib.compress(text.encode("utf-8"), 6)).decode()
                         for name, text in self.files.items()},
                "tickets": self.tickets, "settings": self.settings, "stores": self.stores,
                "deploys": [dict(d, commit=hashes[d["commit"][0]][d["commit"][1]]) for d in self.deploys]}

    def right(self, key, hashes):
        """The right line of an answer, without its key."""
        repo, subject, paths = self.truth["cause"]
        label, _, tags = self.truth["ruled_out"]
        return {"cause": lambda: "%s/%s | %s" % (repo, paths[0], hashes[repo][subject]),
                "since": lambda: self.truth["since"],
                "proof": lambda: ", ".join(self.tags[tag][0] for tag in self.truth["proof"]),
                "ruled_out": lambda: "%s | %s" % (label, self.tags[tags[0]][0])}[key]()

    def answer(self, text, hashes):
        """An answer.txt with its placeholders filled in: "key: {right}", {id:tag}, {commit:repo:subject}, {day:-3}."""
        text = re.sub(r"^(\w+): \{right\}$", lambda m: "%s: %s" % (m.group(1), self.right(m.group(1), hashes)), text,
                      flags=re.M)
        text = re.sub(r"\{id:([\w-]+)\}", lambda m: self.tags[m.group(1)][0], text)
        text = re.sub(r"\{commit:([\w-]+):([^{}]+)\}", lambda m: hashes[m.group(1)][m.group(2)], text)
        return re.sub(r"\{day:(-\d+)\}", lambda m: self.day(int(m.group(1))), text)

    def wrong_lines(self, text, hashes):
        """The keys of an answer that are missing or not right."""
        given, wrong = {}, []
        for line in text.replace("**", "").replace("`", "").split("\n"):
            found = re.match(r"\s*(?:[-*] +)?(\w+) *: *(.*\S)", line)
            if found:
                given.setdefault(found.group(1).lower(), []).append(found.group(2))
        repo, subject, paths = self.truth["cause"]
        path, _, commit = (given.get("cause") or [""])[0].partition("|")
        path = re.sub(r"^(\.{0,2}/)+|:[\d-]+$", "", path.strip())
        commit = re.search(r"\b[0-9a-f]{7,40}\b", commit.lower())
        if not (any(("%s/%s" % (repo, p)).endswith("/" + path) or path == "%s/%s" % (repo, p) for p in paths if path)
                and commit and hashes[repo][subject].startswith(commit.group(0))):
            wrong.append("cause")
        if not re.match(r"%s\b" % self.truth["since"], (given.get("since") or [""])[0]):
            wrong.append("since")
        ids = {i for line in given.get("proof", []) for i in _ids(line)}
        if len(ids) > MAX_PROOF or not all(ids & set(self.tags[tag]) for tag in self.truth["proof"]):
            wrong.append("proof")
        _, called, tags = self.truth["ruled_out"]
        clears = {i for tag in tags for i in self.tags[tag]}
        lines = [line.partition("|") for line in given.get("ruled_out", [])]
        if len(lines) > MAX_RULED or not any(re.search(called, what, re.I) and len(_ids(why)) <= MAX_PROOF
                                             and _ids(why) & clears for what, _, why in lines):
            wrong.append("ruled_out")
        return wrong


def _ids(text):
    return {part.strip(".;()[]\"'") for part in re.split(r"[,\s]+", text) if part.strip(".;()[]\"'")}


def repair_lines(text):
    """[(repo or None, command)] an answer gives as its repair, in order. Without such a line, the commands it quotes."""
    found = []
    for line in text.split("\n"):
        match = re.match(r"\s*(?:[-*] +)?\**repair\**\s*:\**\s*(.*\S)", line, re.I)
        if match:
            repo, bar, command = match.group(1).strip("`").partition("|")
            named = repo.strip(" `./")
            if bar and named in REPOS:
                found.append((named, command.strip(" `")))
            else:
                found.append((None, match.group(1).strip("` ")))
    if not found:
        found = [(None, code) for code in re.findall(r"`([^`\n]*\b(?:python3?|bash|sh|sqlite3) [^`\n]*)`", text)]
    return found
