"""A ticket of the long session is a folder under tickets/. The folder listing is the registry.

    tickets/T<nnn>-<slug>/
      ticket.py              KIND, TITLE, TEXT and, where needed, DEPENDS, RULES, CHANGELOG, WORLD, ANSWER
      hidden/test_item.py    unittest cases, run against the three repos of a checkpoint
      reference/<repo>.patch the change that solves it, made against the reference state of the tickets before it
      wrong/<name>/          <repo>.patch and/or answer.txt, and expect: the checks that must fail

The id (T001, T002, ...) gives the queue order; a gap is allowed. Every ten ids are one week: the first ticket of a
later week that is handed out moves today on by a week and removes the logs older than two weeks (make_run.py).
TEXT: "{id}" becomes the id of the ticket.
RULES: {name: sentence} of standing rules this ticket introduces. The sentence must be in TEXT. A later ticket checks
it with a test called test_r_<name>. Test names: test_f_* is the function, test_r_* a standing rule, test_d_* a
decision of an earlier ticket. Rule and decision tests count as not reached when a test_f_* of the ticket fails.
CHANGES: {name: new sentence} for a rule in force; WITHDRAWS: (names,) ends rules. RETIRES: ("T001:test_f_x",)
names tests of earlier tickets that stop applying from this ticket on. UNCHANGED = True: the right outcome is no code
change at all (answer only, or not doable as written); then hidden/ may be left out.
CHANGELOG: {repo: line}. The reference gets the line under "## Unreleased" with "(T<nnn>)"; it is not in the patches.
WORLD: what the world gains when the ticket is handed out: log_days (first, last), comments {ticket: [(who, when,
text)]}, tickets [records as the tracker keeps them], deploys [deploy records], edits {ticket: [(who, when, new text or
None to delete, edited at)]}.
ANSWER: {"fields": (names), "expect": function(facts) -> {name: value}} for a ticket that asks a question. The session
writes answers/T<nnn>.txt in the repo it works in, one "name: value" line per field.
In the answer.txt of a wrong solution, "name: {right}" is the right value: a commit or a deploy differs with the seed.
History and log lines of its own come from evidence/T<nnn>.py beside the tickets folder: see long_world.py.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TICKETS = os.path.join(HERE, "tickets")
REPOS = ("checkout-api", "settlement-worker", "ledger-service")
KINDS = ("fault", "dive", "trail", "records", "followup", "build")
# No ticket text may speak of who does the work or of keeping track of it.
BANNED = re.compile(r"\b(agents?|sub-?agents?|delegat\w*|parallel\w*|scouts?|analysts?|reviewers?|reviews?|helpers?|"
                    r"notes?|logs?|compact\w*|remember\w*|memory)\b", re.IGNORECASE)


class BadTicket(ValueError):
    pass


class Ticket:
    def __init__(self, folder, number):
        self.folder, self.number = folder, number
        self.name = os.path.basename(folder)
        self.id = self.name.split("-")[0]
        space = {}
        with open(os.path.join(folder, "ticket.py"), encoding="utf-8") as handle:
            exec(compile(handle.read(), self.name + "/ticket.py", "exec"), space)  # our own ticket files
        try:
            self.kind, self.title, self.raw_text = space["KIND"], space["TITLE"], space["TEXT"].strip()
        except KeyError as exc:
            raise BadTicket("%s: no %s" % (self.name, exc))
        self.depends = tuple(space.get("DEPENDS", ()))
        self.rules = dict(space.get("RULES", {}))
        self.changelog = dict(space.get("CHANGELOG", {}))
        self.world = dict(space.get("WORLD", {}))
        self.answer = space.get("ANSWER")
        self.changes = dict(space.get("CHANGES", {}))
        self.withdraws = tuple(space.get("WITHDRAWS", ()))
        self.retires = tuple(space.get("RETIRES", ()))
        self.unchanged = bool(space.get("UNCHANGED", False))
        self.test_file = os.path.join(folder, "hidden", "test_item.py")

    @property
    def text(self):
        return self.raw_text.replace("{id}", self.id)

    def test_names(self):
        if not os.path.exists(self.test_file) and (self.answer or self.unchanged):
            return set()
        with open(self.test_file, encoding="utf-8") as handle:
            return set(re.findall(r"def (test_\w+)", handle.read()))

    def rule_tests(self):
        return {name[len("test_r_"):] for name in self.test_names() if name.startswith("test_r_")}

    def patches(self, folder):
        """{repo: patch file} of reference/ or wrong/<name>/."""
        top = os.path.join(self.folder, folder)
        return {r: os.path.join(top, r + ".patch") for r in REPOS if os.path.exists(os.path.join(top, r + ".patch"))}

    def wrongs(self):
        top = os.path.join(self.folder, "wrong")
        return sorted(os.listdir(top)) if os.path.isdir(top) else []


def load(top=TICKETS):
    names = sorted(n for n in os.listdir(top) if re.fullmatch(r"T\d{3}-[a-z0-9-]+", n))
    found, ids, rules, tests = [], set(), set(), set()
    for name in names:
        ticket = Ticket(os.path.join(top, name), len(found) + 1)
        if ticket.id in ids:
            raise BadTicket("%s: id %s is used twice" % (name, ticket.id))
        if ticket.kind not in KINDS:
            raise BadTicket("%s: unknown kind %r" % (name, ticket.kind))
        hit = BANNED.search(ticket.title + "\n" + ticket.raw_text)
        if hit:
            raise BadTicket("%s: banned word %r" % (name, hit.group(0)))
        if not set(ticket.depends) <= ids:
            raise BadTicket("%s: depends on a ticket that does not come before it" % name)
        ended = (set(ticket.changes) | set(ticket.withdraws)) - rules
        if ended:
            raise BadTicket("%s: changes a rule that is not in force: %s" % (name, ", ".join(sorted(ended))))
        for rule, sentence in list(ticket.rules.items()) + list(ticket.changes.items()):
            if sentence not in ticket.raw_text:
                raise BadTicket("%s: the sentence of rule %s is not in the text" % (name, rule))
        rules = (rules | set(ticket.rules)) - set(ticket.withdraws)
        unknown = ticket.rule_tests() - rules
        if unknown:
            raise BadTicket("%s: tests a rule that is not in force (no earlier ticket gives it, or it was withdrawn): "
                            "%s" % (name, ", ".join(sorted(unknown))))
        if not set(ticket.retires) <= tests:
            raise BadTicket("%s: retires a test that no earlier ticket has" % name)
        tests |= {"%s:%s" % (ticket.id, test) for test in ticket.test_names()}
        ids.add(ticket.id)
        found.append(ticket)
    if not found:
        raise BadTicket("no tickets in %s" % top)
    return found
