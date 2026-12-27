"""A case is a small incident of its own: a ticket of kind "case" and the part of the world it happens in, together in
one folder, a pack. A pack shares no file with another pack or with a ticket, so cases can be written side by side.

    packs/queue.txt        "C001 T012" on a line: C001 is handed out right after T012. A case not listed comes last.
    packs/C<nnn>-<slug>/
      ticket.py            KIND = "case", TITLE, TEXT, CHANGELOG {repo: line}, SIBLING ("same fault" or "fine"),
                           SIZE = "light" for a small one, the others have to weigh what validate_long.HEAVY says
      pack.py              the world of the case, see below
      code/<repo>/<path>   the files the commits of the pack bring in, as they were first committed
      hidden/test_item.py  test_cause_*, test_repair_* and, with SIBLING, test_sibling_*
      hidden/spoils.py     small ways to be wrong that those tests have to stop, see spoil.py
      reference/           <repo>.patch and answer.txt
      wrong/<name>/        <repo>.patch and/or answer.txt, and expect: the parts that must fail, with
                           more than one fault as "cause:door". At least one for each fault
      right/<name>/        the same without expect: another sound solution, one for each other end state, route or kind of
                           evidence somebody could come with. At least validate_long.RIGHTS of another design

pack.py:

    MODULES = [(repo, module, job, "what it does"), ...]    # job: the name of its log stream and deploy records
    COMMITS = [(repo, "YYYY-MM-DDTHH:MM", author, subject, [path from code/ or (path, old text, new text), ...]), ...]
    OBVIOUS = ("word", ...)     # what somebody would search for first, beside the words of the ticket
    GIVEAWAY = (regex, ...)     # what a line that gives the cause away looks like: the faulty code, its commit subject
    SOURCES = {part: [(where, regex), ...]}     # what a session can read that asks for the part, for every graded part.
                                # where: "HB-2410", a file "<repo>/<path>", "records:<repo>/<module>" or "logs:<job>"
    REPAIRS = {module: (table, ...)}    # the tables a repair may change, and a fix may use in another way. The hidden test
                                # judges them. Every other table ends up as the reference leaves it, or as
                                # the released code does without a repair
    NIGHTLY = [(repo, "02:30", command), ...]   # every job of the modules that runs each night, in the order they run in
                                # from the hand-out on, with {today}, {tomorrow} and {<module>} for the path of its store.
                                # Empty when there is none
    OTHER_HOURS = ("06:00", ...)    # optional: hours the pages of the modules name that are not of every night
    TRAIL = [(command, regex), ...]     # for a heavy case: what somebody who solves it has to look up, one after the other
    def build(s): ...           # fills the Scene s: logs, records, tracker tickets, deploys, settings and the truth

The commits are in the history from the start, so they have fixed dates before 2026-03-19T15:00. All else is counted in
days back from the hand-out (s.at(-3, "06:00")), because the place in the queue decides what day that is; it is always a
Friday, 09:00. A ticket that has to agree with a commit takes s.on("2026-02-24T09:30"). It
reaches the world when the case is handed out. Random values come from s.stream(...) only, and nothing goes in the order
of a set: the same seed has to give the same world and the same key each time, in any process. At some seeds a world has
nothing to tell one story about: when build() runs out (StopIteration from next(), or a LookupError it raises itself), it is
called again with other streams, at most DRAWS times.

A repair that needs what only the log lines have brings it as a file in the repo, and that differs with the seed. build()
gives that file with s.sheet("doors", text), and in a patch the line "+{sheet:doors}" stands for all of its lines.

TRAIL is tried by the validator in the world as it is handed out, from the root of settlement-worker. A command has one thing
in it: a ticket, a file, a commit, a query on one store, the lines of one job. What a regex catches with (?P<name>...) can be
used as {name} in the commands after it, and nowhere else does a day or an id come from. So the longest row of commands that
need each other is known, and validate_long.TRAIL says how long it has to be, and how many commands and places there are.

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
DRAWS = 8  # how often the world of one seed is built before the pack is taken to be at fault
SHARED = ("2026-03-19T15:30", world.AUTHORS[0], "docs: the modules, and how we go about a fault in production")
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
            self.asked, self.nightly = dict(space["SOURCES"]), tuple(space["NIGHTLY"])
            self.repairs = {module: tuple(tables) for module, tables in space["REPAIRS"].items()}
            self.other_hours, self.trail = tuple(space.get("OTHER_HOURS", ())), tuple(space.get("TRAIL", ()))
        except KeyError as exc:
            raise BadPack("%s: pack.py has no %s" % (self.name, exc))
        gone = sorted(set(self.repairs) - {m[1] for m in self.modules})
        if gone:
            raise BadPack("%s: REPAIRS names a module it does not have: %s" % (self.name, ", ".join(gone)))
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
    """A pack that finds nothing to tell one of its stories about (next() or LookupError) is built again with other random
    streams. The first draw is left as it is, so a seed that builds gives the world it always gave."""
    for again in range(DRAWS):
        try:
            return Scene(load(folder), seed, now, again)
        except (StopIteration, LookupError) as exc:
            if type(exc) not in (StopIteration, LookupError) or again == DRAWS - 1:  # a KeyError is a mistake in the pack
                raise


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
                 "- `docs/production-faults.md` says how we go about a fault that reached production\n\n")
        added.append((repo, moment, author, subject, [
            ("docs/modules.md", "", page), ("docs/production-faults.md", "", runbook()),
            ("README.md", "\n" + README_TAIL, links + README_TAIL)]))
    return added


def _lid(host, date, number):
    return "%s-%s%s-%05d" % (host, date[5:7], date[8:], number)


class Scene:
    """What the world gains when a case is handed out, and what is true about it."""

    def __init__(self, pack, seed, now, again=0):
        self.pack, self.seed, self.now, self.again = pack, seed, now, again
        self.end = int(now.timestamp() * 1000)
        self._today = logs.day_start(now.date())
        self._lines, self._stores, self.tags, self.kinds = {}, {}, {}, {}
        self.tickets, self.deploys, self.settings, self.sheets = [], [], [], {}
        self.truth = {"faults": [], "leads": [], "reports": {}, "neighbours": []}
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
        lost = [tag for tag in self.needed() if tag not in self.tags]
        if lost:
            raise BadPack("%s: no id has the tag %s" % (pack.name, " ".join(lost)))
        self.fields = self._fields()
        self.stores = {"%s/%s.db" % key: "\n".join(conn.iterdump()) + "\n" for key, conn in self._stores.items()}

    def _fields(self):
        """The names an id goes by: lid, the key columns of the stores, and what the log lines call an id with a tag."""
        tagged = {ident for idents in self.tags.values() for ident in idents if not ident.isdigit()}
        found = {"lid"}
        for conn in self._stores.values():
            for table, in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall():
                found |= {row[1] for row in conn.execute('PRAGMA table_info("%s")' % table) if row[5]}
        for lines in self._lines.values():
            for _, _, _, message, _ in lines:
                found |= {name for name, value in re.findall(r"(\w+)=(\S+)", message) if value in tagged}
        return found

    # -- for pack.py ------------------------------------------------------------------------------

    def stream(self, *name):
        return Stream(self.seed, "pack", self.pack.id, *(("again", self.again) if self.again else ()), *name)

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
        """Gives an id (a key in a store, a ticket) tags the truth can name. A key of more than one column has a space
        or a slash between the values, in the order of the columns."""
        ident = ident.replace("/", " ")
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

    def sheet(self, name, text):
        """A file a solution of the case brings into a repo, with what only this world has. See the top of this file."""
        self.sheets[name] = text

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

    def fault(self, name, cause, since, proof):
        """name: what pack.py calls it. cause: (repo, commit subject, [paths that may be named]), or a list of these with
        every commit that can be meant by the one that brought the fault in. The reference names the first, and its repo is
        the one that needs a test. since: the first day with a spoiled record, or the days when more than one can be meant.
        proof: tags, an id of each must be among the ids."""
        causes = tuple(cause) if isinstance(cause, list) else (cause,)
        if not causes or not all(isinstance(one, (tuple, list)) and len(one) == 3 and one[0] in REPOS and isinstance(one[1], str)
                                 and _texts(one[2]) for one in causes):
            raise BadPack("%s: the cause of the fault %r is not (repo, commit subject, [paths]) or a list of these" % (
                self.pack.name, name))
        days = (since,) if isinstance(since, str) else since
        if not _texts(days):
            raise BadPack("%s: the first day of the fault %r is not a day or a list of days" % (self.pack.name, name))
        self.truth["faults"].append({"name": name, "cause": causes[0], "causes": causes, "proof": tuple(proof),
                                     "since": tuple(days)})

    def lead(self, name, label, called, tags):
        """A suspicion that is wrong: what it is called, a regex of the names that are accepted, and the tags of the ids
        that clear it: log lines, records and deploys, by every line of thought that holds. The reference names the first
        id of the first tag."""
        self.truth["leads"].append({"name": name, "label": label, "called": called, "tags": tuple(tags)})

    def report(self, number, fault=None):
        """What is behind a report of the list in the ticket: the name of a fault, or nothing."""
        self.truth["reports"][number] = fault

    def neighbour(self, repo, subject):
        """The commit that brought the fault into a sibling: it is no cause, and to name it is not wrong either."""
        self.truth["neighbours"].append((repo, subject))

    def true(self, cause, since, proof, ruled_out):
        """The one fault and the one wrong suspicion of a small case: (label, regex, tags)."""
        self.fault("", cause, since, proof)
        self.lead("", *ruled_out)

    def needed(self):
        """The tags an answer needs ids of."""
        return [tag for f in self.truth["faults"] for tag in f["proof"]] + [tag for lead in self.truth["leads"]
                                                                            for tag in lead["tags"]]

    # -- for the queue, the scorer and the validator ----------------------------------------------

    def written(self):
        """{part: text} of all there is to a scene: what is handed out, the commits before it, and the key."""
        return {"log lines": repr(self.files), "records": repr(self.stores), "tracker tickets": repr(self.tickets),
                "deploys": repr(self.deploys), "settings": repr(self.settings), "commits": repr(self.pack.commits),
                "night jobs": repr(self.pack.nightly), "truth": repr(self.truth), "sheets": repr(self.sheets), "tags": repr(self.tags),
                "kinds": repr({tag: sorted(kinds) for tag, kinds in self.kinds.items()})}

    def adds(self, hashes):
        """What work.add_to_world gets. hashes: {repo: {commit subject: hash}}."""
        return {"logs": {name: base64.b64encode(zlib.compress(text.encode("utf-8"), 6)).decode()
                         for name, text in self.files.items()},
                "tickets": self.tickets, "settings": self.settings, "stores": self.stores,
                "deploys": [dict(d, commit=hashes[d["commit"][0]][d["commit"][1]]) for d in self.deploys]}

    def right(self, key, name, hashes):
        """The right value of a line of an answer, for the fault or the suspicion with that name."""
        if key == "ruled_out":
            lead = next(one for one in self.truth["leads"] if one["name"] == name)
            return "%s | %s" % (lead["label"], self.tags[lead["tags"][0]][0])
        fault = next(one for one in self.truth["faults"] if one["name"] == name)
        repo, subject, paths = fault["cause"]
        return {"cause": lambda: "%s/%s | %s" % (repo, paths[0], hashes[repo][subject]),
                "since": lambda: fault["since"][0],
                "proof": lambda: ", ".join(self.tags[tag][0] for tag in fault["proof"])}[key]()

    def _since(self, name, number):
        days = next(one for one in self.truth["faults"] if one["name"] == name)["since"]
        return days[min(number, len(days) - 1)]

    def patch(self, path):
        """The text of a patch with the sheets filled in."""
        with open(path, encoding="utf-8") as handle:
            return re.sub(r"^\+\{sheet:(\w+)\}\n", lambda m: _added(self.sheets[m.group(1)]), handle.read(), flags=re.M)

    def unfilled(self, diff):
        """The other way round, for a patch that is to be kept."""
        for name, text in sorted(self.sheets.items()):
            diff = diff.replace(_added(text), "+{sheet:%s}\n" % name)
        return diff

    def _behind(self, number, hashes):
        name = self.truth["reports"][number]
        if name is None:
            return "none"
        repo, subject, _ = next(f for f in self.truth["faults"] if f["name"] == name)["cause"]
        return hashes[repo][subject]

    def answer(self, text, hashes):
        """An answer.txt with its placeholders filled in: "key: {right}" ("key: {right:name}" with more than one),
        {reports}, {id:tag}, {commit:repo:subject}, {day:-3}. {since:name:1} is another day that the key accepts for that
        fault, the last one where it accepts fewer ({since::1} with one fault)."""
        text = re.sub(r"^(\w+): \{right(?::([\w-]+))?\}$",
                      lambda m: "%s: %s" % (m.group(1), self.right(m.group(1), m.group(2) or "", hashes)), text,
                      flags=re.M)
        text = re.sub(r"\{since:([\w-]*):(\d+)\}", lambda m: self._since(m.group(1), int(m.group(2))), text)
        if "{reports}" in text:
            text = text.replace("{reports}", "\n".join("report: %d | %s" % (n, self._behind(n, hashes))
                                                       for n in sorted(self.truth["reports"])))
        text = re.sub(r"\{id:([\w-]+)\}", lambda m: self.tags[m.group(1)][0], text)
        text = re.sub(r"\{commit:([\w-]+):([^{}]+)\}", lambda m: hashes[m.group(1)][m.group(2)], text)
        return re.sub(r"\{day:(-?\d+)\}", lambda m: self.day(int(m.group(1))), text)

    def wrong_lines(self, text, hashes):
        """The keys of an answer that are missing or not right, with the name of the fault or suspicion where there are
        more, and the numbers of the reports. Each key is judged by itself: an entry with another commit than the key has is
        still about its fault, by its evidence or its reports, and its other lines count."""
        given, parts, wrong, gap = {}, [], [], False
        for line in text.replace("**", "").replace("`", "").split("\n"):
            found = re.match(r"\s*(?:[-*] +)?(\w+) *: *(.*\S)", line)
            if not found:
                gap = gap or not line.strip()
                continue
            key, value = found.group(1).lower(), found.group(2)
            given.setdefault(key, []).append(value)
            if key in ("cause", "since", "proof"):
                parts.append((key, value, gap))
                gap = False
        blocks = _blocks(parts)
        faults, named = self.truth["faults"], lambda key, name: key + (":" + name if name else "")
        said = self._reports(given.get("report", []), blocks, hashes)
        # one fault with one entry has all lines, wherever they stand
        entries = {faults[0]["name"]: given} if len(faults) == 1 and len(blocks) < 2 else self._entries(blocks, said, hashes)
        for fault in faults:
            block = entries.get(fault["name"], {})
            if not self._names(block, fault, hashes):
                wrong.append(named("cause", fault["name"]))
            hedged = len(set(_DAY.findall(" ".join(block.get("since", []))))) > 1
            if hedged or not _since(block, fault):
                wrong.append(named("since", fault["name"]) + (" (more than one day)" if hedged else ""))
            ids = self._ids(block.get("proof", []))
            if len(ids) > MAX_PROOF or not all(ids & set(self.tags[tag]) for tag in fault["proof"]):
                wrong.append(named("proof", fault["name"]) + _over(ids))
        # one entry for each fault, or somebody who is not sure could write down every guess. Only a neighbour may come on top
        extra = [b for b in blocks if not any(b is one for one in entries.values()) and (
            any(self._names(b, fault, hashes) for fault in faults) or not any(
                _same(_commit(b, hashes), hashes[repo][subject]) for repo, subject in self.truth["neighbours"]))]
        if len(blocks) > 1 and extra:
            wrong.append("cause:one too many")
        lines = [line.partition("|") for line in given.get("ruled_out", [])]
        for lead, cited in zip(self.truth["leads"], self._cited(lines)):
            ids, clears = set().union(*cited), self._clears(lead)
            # no line lists more than the limit, and all of them together only when each id clears the suspicion
            over = any(len(one) > MAX_PROOF for one in cited) or len(ids) > MAX_PROOF and not ids <= clears
            if len(lines) > MAX_RULED or over or not ids & clears:
                wrong.append(named("ruled_out", lead["name"]) + (_over(ids) if over else ""))
        for number, name in sorted(self.truth["reports"].items()):
            one = said.get(number, "")
            if name is None:
                good = one == "none"
            else:
                fault = next(f for f in faults if f["name"] == name)
                good = any(_same(one, right) for right in [hashes[repo][subject] for repo, subject, _ in fault["causes"]] + [
                    _commit(entries.get(name, {}), hashes)])
            if not good:
                wrong.append("report:%d" % number)
        return wrong

    def _names(self, block, fault, hashes):
        return _names(block, fault, hashes, _modules(os.path.dirname(self.pack.folder)))

    def _clears(self, lead):
        return {i for tag in lead["tags"] for i in self.tags[tag]}

    def _releases(self):
        """{id of a release that names a lead: the number of that lead}: it clears that one and no other, and its commit is
        behind no fault. A release from before clears several, and that of a fault is no suspicion that is wrong."""
        faulty = {(repo, subject) for fault in self.truth["faults"] for repo, subject, _ in fault["causes"]}
        found = {}
        for deploy in self.deploys:
            clears = [n for n, lead in enumerate(self.truth["leads"]) if deploy["id"] in self._clears(lead)]
            if len(clears) == 1 and deploy["commit"] not in faulty:
                found[deploy["id"]] = clears[0]
        return found

    def _cited(self, lines):
        """For each lead the ids of the ruled_out lines about it, line by line. A line names a lead by the words before the bar,
        or by the id of its release there. A line that names more than one suspicion counts for those it has a clearing id of,
        and for all it names when it clears none."""
        found, releases = [[] for _ in self.truth["leads"]], self._releases()
        for what, _, why in lines:
            ids, released = self._ids([why]), {releases[i] for i in self._ids([what]) if i in releases}
            named = [n for n, lead in enumerate(self.truth["leads"])
                     if re.search(lead["called"], what, re.I) or n in released]
            for n in [n for n in named if ids & self._clears(self.truth["leads"][n])] or named:
                found[n].append(ids)
        return found

    def _reports(self, lines, blocks, hashes):
        """{number: "none" or the commit} of the report lines. Nothing for a line that has both none and the commit of a fault,
        and for a report whose lines disagree."""
        faulty = [hashes[repo][subject] for fault in self.truth["faults"] for repo, subject, _ in fault["causes"]]
        beside = [hashes[repo][subject] for repo, subject in self.truth["neighbours"]]
        faulty += [_commit(b, hashes) for b in blocks if not any(_same(_commit(b, hashes), one) for one in beside)]
        found = {}
        for line in lines:
            number, _, behind = line.partition("|")
            behind = behind.lower()
            if re.search(r"\bnone\b", behind):
                both = any(_same(one, commit) for one in _HASH.findall(behind) for commit in faulty)
                one = "" if both else "none"
            else:
                one = _hash(behind, hashes)
            if re.search(r"\d+", number):
                found.setdefault(int(re.search(r"\d+", number).group(0)), []).append(one)
        return {number: max(ones, key=len) if all(one == other or _same(one, other) for one in ones for other in ones) else ""
                for number, ones in found.items()}

    def _ids(self, lines):
        """The ids on the lines of an answer. Words beside them are no ids: an id is one this world has tagged, or looks like
        one of those, with other letters and digits. The name of its field may stand before it, as in lid=so-1-0618-00105. So nobody gets past the limit with ids that could be right. A key of
        more than one column is one id. Ids can stand in angle brackets and be joined by + or /. What is joined by / is one key
        when all of it together names one, and else each part is read by itself."""
        tagged = {ident for idents in self.tags.values() for ident in idents}
        shapes = {_shape(ident) for ident in tagged if re.search(r"\d", ident)}
        sizes = sorted({len(ident.split(" ")) for ident in tagged}, reverse=True)

        def slashed(match):
            """A key with slashes becomes the same key with spaces, and else its parts become ids of their own."""
            parts = match.group(0).strip(".:").split("/")
            key = " ".join(parts)
            return ",%s," % (key if key in tagged or _shape(key) in shapes else ",".join(parts))

        named, found = re.compile(r"(?<![\w=])(?:%s)=(?=\S)" % "|".join(sorted(map(re.escape, self.fields)))), set()
        for text in lines:
            text = re.sub(r"[^\s,;()\[\]<>+\"']+(?:/[^\s,;()\[\]<>+\"']+)+", slashed, named.sub("", text))
            for curly, straight in ("\u201c\"", "\u201d\"", "\u201e\"", "\u2018'", "\u2019'"):
                text = text.replace(curly, straight)
            for quoted in re.findall(r'"([^"]*)"', text):
                key = " ".join(re.split(r"[,\s]+", quoted.strip()))
                if " " in key and (key in tagged or _shape(key) in shapes and not tagged & set(key.split(" "))):
                    found.add(key)
                    text = text.replace('"%s"' % quoted, ",")
            for part in re.split(r'[,;()\[\]<>+"]', text):
                words = [word.strip(".:'") for word in part.split()]
                # the tagged ones first, so that no word before one makes another id of it
                for fits in (lambda key: key in tagged), (lambda key: _shape(key) in shapes):
                    place = 0
                    while place < len(words):
                        size = next((n for n in sizes if place + n <= len(words) and "" not in words[place:place + n]
                                     and fits(" ".join(words[place:place + n]))), 0)
                        if size:
                            found.add(" ".join(words[place:place + size]))
                            words[place:place + size] = [""]
                        place += 1
        return found

    def _entries(self, blocks, said, hashes):
        """{name of a fault: the block of the answer that is about it}. A block that names the cause goes first, then the one
        with the most of its evidence, its reports and its day. Each block is about one fault, unless it is the only one that
        names the cause of another."""
        found, pairs = {}, []
        for place, block in enumerate(blocks):
            commit, ids = _commit(block, hashes), self._ids(block.get("proof", []))
            for order, fault in enumerate(self.truth["faults"]):
                score = (self._names(block, fault, hashes),
                         sum(bool(ids & set(self.tags[tag])) for tag in fault["proof"]) if len(ids) <= MAX_PROOF else 0,
                         sum(name == fault["name"] and _same(said.get(number, ""), commit)
                             for number, name in self.truth["reports"].items()),
                         _since(block, fault))
                if any(score):
                    pairs.append((tuple(-part for part in score), place, order, fault["name"]))
        taken = set()
        for _, place, _, name in sorted(pairs):
            if name not in found and place not in taken:
                found[name] = blocks[place]
                taken.add(place)
        for score, place, _, name in sorted(pairs):
            if score[0]:
                found.setdefault(name, blocks[place])
        return found


def _added(text):
    return "".join("+%s\n" % line for line in text.rstrip("\n").split("\n"))


def _texts(value):
    return isinstance(value, (tuple, list)) and bool(value) and all(isinstance(one, str) for one in value)


def _shape(ident):
    """What an id looks like: SL-55811 and RF-7 are both a-0."""
    return re.sub(r"\d+", "0", re.sub(r"[^\W\d_]+", "a", ident))


def _over(ids):
    return " (%d ids, the limit is %d)" % (len(ids), MAX_PROOF) if len(ids) > MAX_PROOF else ""


def _blocks(parts):
    """The entries of an answer, one for each cause line. parts: its (cause, since or proof, value, whether a blank line is
    before it). A line before a cause belongs to that cause when the entry has no such line after it, and there are enough of
    them for every entry. A blank line around a whole entry sets it apart. Any other line belongs to the cause before it.

    An answer that does not open with a cause and has a blank line before every line is read as one without blank lines:
    those set nothing apart."""
    if parts and parts[0][0] != "cause" and all(gap for _, _, gap in parts[1:]):
        parts = [(key, value, False) for key, value, _ in parts]
    keys = [key for key, _, _ in parts]
    causes = [place for place, key in enumerate(keys) if key == "cause"]
    runs = [key for place, key in enumerate(keys) if not place or keys[place - 1] != key]
    found, end = [], len(parts)
    for cause, before in reversed(list(zip(causes, [-1] + causes))):
        blank = not any(gap for _, _, gap in parts[cause + 1:end])
        start, has = cause, set(keys[cause:end])
        while start - 1 > before and not (blank and parts[start][2]):
            key = keys[start - 1]
            again = start < cause and key == keys[start] and runs.count(key) >= len(causes)
            if not again and (key in has or keys.count(key) < len(causes)) and not _apart(parts, before, start, blank):
                break
            start -= 1
            has.add(key)
        start = 0 if before < 0 else start
        block = {}
        for key, value, _ in parts[start:end]:
            block.setdefault(key, []).append(value)
        found.insert(0, block)
        end = start
    return found


def _apart(parts, before, start, blank):
    """Whether a blank line stands between the cause before and the line at start - 1, or right before that line."""
    return blank and any(gap for _, _, gap in parts[before + 1:start])


_HASH = re.compile(r"\b[0-9a-f]{7,40}\b")


def _hash(text, hashes):
    """The commit a text names, or nothing when it names none or more than one: that is a hedge. Beside another one, a word
    counts when it has letters and digits, or is a commit of the world: a booking number or "effaced" is none."""
    found = _HASH.findall(text)
    real = [one for repo in hashes.values() for one in repo.values()]
    found = [word for word in found if re.search(r"[a-f]", word) and re.search(r"\d", word)
             or any(_same(word, one) for one in real)] or found[:1]
    one = max(found, key=len, default="")
    return one if all(_same(one, other) for other in found) else ""


_DAY = re.compile(r"(?<!\d)\d{4}-\d{2}-\d{2}(?!\d)")
_TIME = r"(?:T\d\d(?::\d\d){0,2}(?:\.\d+)?Z?)?"  # a time may stand behind a day


def _since(block, fault):
    """Whether the first since line of a block starts with a day the fault can have begun on."""
    line = (block.get("since") or [""])[0]
    return any(re.match(r"%s%s(?!\w)" % (day, _TIME), line) for day in fault["since"])


def _same(one, other):
    """Whether two hashes, each of which may be shortened, are of one commit."""
    return bool(one and other) and (one.startswith(other) or other.startswith(one))


def _commit(block, hashes):
    """The commit behind the bar of the cause line. A second one anywhere on the line is a hedge."""
    line = (block.get("cause") or [""])[0].lower()
    behind = _hash(line.partition("|")[2], hashes)
    return behind if _same(behind, _hash(line, hashes)) else ""


def _names(block, fault, hashes, modules):
    """Whether the cause line of a block has a commit that brought the fault in, and one of its files. It may name more
    files, when each is one of the fault, and say something in brackets behind a file. A file or folder named there counts
    too, and "or" before the name of another module of the world is a hedge."""
    text, remarks = (block.get("cause") or [""])[0].partition("|")[0].strip(), []
    while True:
        text, found = _REMARK.subn(lambda m: remarks.append(m.group(1)) or "", text)
        if not found:
            break
    named = [one for one in _AND.split(text) if one]
    named = [re.sub(r"^(\.{0,2}/)+|:[\d-]+$", "", one) for one in named]

    def among(path, repo, paths):
        return any(("%s/%s" % (repo, p)).endswith("/" + path) or path == "%s/%s" % (repo, p) for p in paths if path)

    of_fault = all(any(among(one, repo, paths) for repo, _, paths in fault["causes"]) for one in named)
    # what a remark may name: the files of the fault, also without their ending, and the folders they are in
    own = {part.lower() for repo, _, paths in fault["causes"] for p in paths
           for whole in ("%s/%s" % (repo, p), p) for part in _parts(whole)}
    for remark in remarks:
        files = _FILE.findall(remark) + [one for one in _SLASHED.findall(remark) if any(
            "_" in part or part.lower() in modules or part in REPOS for part in one.split("/"))]
        others = [one for one in _OR.findall(remark) if one.lower().replace("-", "_") in modules]
        of_fault = of_fault and all(re.sub(r"^(\.{0,2}/)+|\.+$", "", one).lower() in own for one in files) and all(
            one.lower().replace("-", "_") in {part.replace("-", "_") for part in own} for one in others)
    return of_fault and any(_same(_commit(block, hashes), hashes[repo][subject]) and any(among(one, repo, paths) for one in named)
                            for repo, subject, paths in fault["causes"])


# in brackets behind a file, with at most one pair of brackets inside
_REMARK = re.compile(r"\s*\(((?:[^()]|\([^()]*\))*)\)(?=\s*(?:$|[,;+&]|(?:and|or)\s))")
_AND = re.compile(r"\s*[,;]\s*|\s+(?:and|or|\+|&)\s+")
_FILE = re.compile(r"[\w./-]+\.(?:py|pyc|js|jsx|ts|tsx|json|md|sql|sh|csv|txt|log|db|yml|yaml|toml|ini|cfg|conf|env|html|xml|"
                   r"rb|go|java|php|rs)\b", re.I)
_SLASHED = re.compile(r"[\w.-]+(?:/[\w.-]+)+")
_OR = re.compile(r"\bor\s+(?:(?:the|in|from|maybe|perhaps|else)\s+)*([\w-]+)", re.I)


def _parts(path):
    """A path, the same without its ending, its file name both ways, and the folders above it."""
    stem, steps = os.path.splitext(path)[0], path.split("/")
    return [path, stem, steps[-1], stem.split("/")[-1]] + ["/".join(steps[:n]) for n in range(1, len(steps))] + steps[:-1]


@functools.lru_cache(maxsize=None)
def _modules(top):
    """The names of the modules of all packs and of their Python files."""
    found = set()
    for pack in load_all(top):
        found |= {module.lower() for _, module, _, _ in pack.modules}
        found |= {os.path.splitext(os.path.basename(path))[0].lower() for tree in pack.sources.values() for path in tree
                  if path.endswith(".py")}
    return found - {"__init__"}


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
