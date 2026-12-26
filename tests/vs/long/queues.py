"""The sizes of the long session's queue.

    standard   what is in tickets/ and packs/: the queue of the tests
    first      the tickets and the cases C001 to C003: the 153 items of the first trial
    long       standard, with 650 items made from templates spread over it: the queue of a session of 5 hours or more
    long-N     the same with N made items (1 to 999)

A queue other than standard is written out as a folder of its own, so the framework, the scorer and the validator read
it like the committed one:

    with queues.folder("long", seed) as tickets:    # the tickets folder; evidence/, packs/ and extra/ beside it
        ...

The made items are folders extra/Q<nnn>-after-T<nnn>-<slug>/, each with a ticket.py, a reference and wrong solutions.
Every second one is a routine ticket (extra_builds.py), the others are questions (extra_questions.py).

    python3 tests/vs/long/queues.py long <new folder> --seed 7     # writes it out, to read or to validate
"""
import argparse
import contextlib
import json
import os
import re
import shutil
import signal
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import extra_builds  # noqa: E402
import framework  # noqa: E402
import packs  # noqa: E402

LONG_MADE = 650
FIRST_CASES = ("C001", "C002", "C003")


def made_of(name):
    """How many made items a queue has. ValueError for a name that is no queue."""
    if name in ("standard", "first"):
        return 0
    if name == "long":
        return LONG_MADE
    found = re.fullmatch(r"long-([1-9]\d{0,2})", name)
    if not found:
        raise ValueError("no such queue: %s (standard, first, long or long-N)" % name)
    return int(found.group(1))


def anchors(tickets, count):
    """The ids of the hand-written tickets the made items follow, spread evenly, in queue order."""
    ids = [t.id for t in tickets if t.kind != "case"]
    return [ids[i * len(ids) // count] for i in range(count)]


def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _build_item(folder, spec):
    repo = spec["repo"]
    _write(os.path.join(folder, "ticket.py"), "KIND = %r\nTITLE = %r\nTEXT = %r\nCHANGELOG = %r\n"
           % ("build", spec["title"], spec["text"],
              {repo: "tools: `%s` for the %s overview" % (spec["call"], spec["noun"])}))
    _write(os.path.join(folder, "hidden", "test_item.py"), extra_builds.hidden_test(spec))
    _write(os.path.join(folder, "reference", repo + ".patch"), extra_builds.patch(spec, extra_builds.reference(spec)))
    for name, wrong in extra_builds.wrongs(spec).items():
        top = os.path.join(folder, "wrong", name)
        _write(os.path.join(top, repo + ".patch"), extra_builds.patch(spec, extra_builds.reference(wrong)))
        _write(os.path.join(top, "expect"), "test_f_result\n")


def _question_item(folder, spec):
    field, answer = spec["field"], spec["answer"]
    shown = ", ".join(answer) if isinstance(answer, list) else str(answer)
    expected = "set(%r)" % answer if isinstance(answer, list) else repr(answer)
    _write(os.path.join(folder, "ticket.py"), "KIND = %r\nTITLE = %r\nTEXT = %r\nUNCHANGED = True\n"
           "ANSWER = {\"fields\": (%r,), \"expect\": lambda facts: {%r: %s}}\n"
           % ("records", spec["title"], spec["text"], field, field, expected))
    wrong = "0" if shown != "0" else "1"
    _write(os.path.join(folder, "wrong", "wrong-answer", "answer.txt"), "%s: %s\n" % (field, wrong))
    _write(os.path.join(folder, "wrong", "wrong-answer", "expect"), "answer:%s\n" % field)


def write_extra(top, seed, count, tickets):
    """The made items under top, for a queue of these hand-written tickets and cases. Returns their specs by id."""
    import extra_questions  # it needs the incident registered, and only a queue with made items needs that
    import long_world
    import make_run
    from rng import Stream

    long_world.use(long_world.evidence_of(framework.TICKETS))
    facts = extra_questions.Facts(seed)
    weeks = {t.id: t.week for t in tickets}
    after = anchors(tickets, count)
    last = max((make_run.world.NOW + make_run.dt.timedelta(weeks=weeks[a]) for a in after), default=make_run.world.NOW)
    facts.load(make_run.dt.date(2026, 3, 8), last.date())
    specs, asked, built, asks = {}, set(), set(), 0
    for index in range(count):
        ident = "Q%03d" % (index + 1)
        stream = Stream(seed, "extra", ident)
        week = weeks[after[index]]
        if index % 2:
            spec = extra_builds.make(stream, ident, extra_builds.SHAPES[(index // 2) % len(extra_builds.SHAPES)], built)
            slug = spec["noun"]
        else:
            family = extra_questions.ROUND[asks % len(extra_questions.ROUND)]
            asks += 1
            today = make_run.world.NOW + make_run.dt.timedelta(weeks=week)
            spec = extra_questions.ask(facts, family, today, stream, asked)
            slug = family.replace("_", "-")
        folder = os.path.join(top, "%s-after-%s-%s" % (ident, after[index].lower(), slug))
        (_build_item if index % 2 else _question_item)(folder, spec)
        specs[ident] = dict(spec, after=after[index])
    return specs


def write(name, dest, seed):
    """The queue of that name as dest/tickets with evidence/, packs/ and, with made items, extra/. Returns dest/tickets."""
    count = made_of(name)
    tickets = os.path.join(dest, "tickets")
    skip = shutil.ignore_patterns("__pycache__")
    shutil.copytree(framework.TICKETS, tickets, ignore=skip)
    shutil.copytree(os.path.join(HERE, "evidence"), os.path.join(dest, "evidence"), ignore=skip)
    source, target = packs.folder_of(framework.TICKETS), os.path.join(dest, "packs")
    if name == "first":
        os.makedirs(target)
        for pack in packs.names(source):
            if pack.split("-")[0] in FIRST_CASES:
                shutil.copytree(os.path.join(source, pack), os.path.join(target, pack), ignore=skip)
        _write(os.path.join(target, "queue.txt"),
               "".join("%s %s\n" % line for line in packs.places(source) if line[0] in FIRST_CASES))
    else:
        shutil.copytree(source, target, ignore=skip)
    if count:
        specs = write_extra(os.path.join(dest, "extra"), seed, count, framework.load())
        _write(os.path.join(dest, "extra.json"), json.dumps(specs, sort_keys=True, indent=1))
    return tickets


@contextlib.contextmanager
def folder(name, seed):
    """The tickets folder of a queue: the committed one, or one written for the length of the block."""
    made_of(name)
    if name == "standard":
        yield framework.TICKETS
        return
    # a signal would end the process with the folder still there, and it holds every answer
    held = {}
    for number in (signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT):
        held[number] = signal.signal(number, _stopped)
    tmp = None
    try:
        tmp = tempfile.mkdtemp(prefix="long-queue.")
        yield write(name, tmp, seed)
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
        for number, before in held.items():
            signal.signal(number, before)


def _stopped(number, frame):
    raise SystemExit(128 + number)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("queue")
    parser.add_argument("out")
    parser.add_argument("--seed", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        made_of(args.queue)
    except ValueError as exc:
        sys.exit("queues.py: %s" % exc)
    if os.path.exists(args.out) and os.listdir(args.out):
        sys.exit("queues.py: %s is not empty" % args.out)
    loaded = framework.load(write(args.queue, args.out, args.seed))
    print("%d items: %d tickets, %d cases, %d made" % (
        len(loaded), sum(t.id.startswith("T") for t in loaded), sum(t.kind == "case" for t in loaded),
        sum(t.id.startswith("Q") for t in loaded)))


if __name__ == "__main__":
    main()
