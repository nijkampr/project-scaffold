"""How the hidden tests find the step that puts the stored data right. It is found, not told: the schedule, a subcommand
of the worker's CLI, or a script (.py or .sh) the fix added, or changed and gave a __main__ block, in any of the three
repos. Subcommands, options and choices are those --help lists. The tests of an incident add steps of their own.

facts.json is written next to this file by score.py."""
import argparse
import contextlib
import datetime as dt
import io
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile

from settlement_worker import cli
from settlement_worker.scheduler import jobs, plan, runner

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "facts.json"), encoding="utf-8") as _facts:
    FACTS = json.load(_facts)

REPOS = ("checkout-api", "settlement-worker", "ledger-service")
STUCK = ("1", "3")  # the jobs J-hidden1 and J-hidden3 need the step, so one that takes a single job is seen
SEARCH_SECONDS = 40  # for each search
MAX_TRIES = 300  # steps, for each search
MAX_FILLINGS = 8  # ways to fill in the options that take a value
MAX_DEPTH = 3  # subcommands below one another
MERCHANTS = {}  # the number of a job to its merchant, where the merchant matters


def moment(text):
    return dt.datetime.strptime(text[:13], "%Y-%m-%dT%H")


def lines_of(switches, valued, words, subcommands):
    """The argument lists to try for one level of a command. switches: options without a value. valued: per option with
    one, its (option, value) choices. words: positional arguments. subcommands: (name, the level below it)."""
    chosen = [[]] + [[s] for s in switches] + ([list(switches)] if len(switches) > 1 else [])
    filled = [[]]
    if valued:
        filled += [list(itertools.chain.from_iterable(one))
                   for one in itertools.islice(itertools.product(*valued), MAX_FILLINGS)]
    own = [s + v for s in chosen for v in filled]
    if not subcommands:
        yield from (word + options for word in words for options in own)
    for name, level in subcommands:
        for tail in lines_of(*level()):
            yield from (options + [name] + tail for options in own)


def guess(name):
    """The values to try for an argument, by the words of its name. Two where one of them would leave out everything: a
    large number of hours is all of the past when looked back on, and none of it as a least age."""
    words = name.lower().replace("-", "_").split("_")
    moment_now = moment(FACTS["now"]) + dt.timedelta(days=1)
    for parts, found in (
            (("hours", "days", "weeks", "age"), ["10000", "1"]),
            (("limit", "max", "count", "batch", "size", "lookback", "window"), ["10000"]),
            (("before", "until", "as", "now", "today", "upto", "cutoff"),
             [moment_now.strftime("%Y-%m-%d"), moment_now.strftime("%Y-%m-%dT%H:%M:%SZ")]),
            (("since", "from", "date", "after"), [FACTS["oldest"][:10]]),
            (("db", "database", "path"), ["{db}"]),
            (("merchant", "shop"), ["{merchant}"] if MERCHANTS else ["all"]),
            (("job",), ["{job}"]), (("event", "id"), ["{event}"]),
            (("code",), ["E_SCHEMA"]), (("type",), ["entry.booked"]),
            (("confirm", "force", "yes"), ["yes"])):
        if any(part in words for part in parts):
            return found
    return ["all"]


def values(name, choices):
    return [str(c) for c in choices] if choices else guess(name)


def expanded(argv, path):
    """One argument list per stuck job where it names one, the database filled in."""
    ones = STUCK if any(name in a for a in argv for name in ("{job}", "{event}", "{merchant}")) else STUCK[:1]
    return [[a.replace("{db}", path).replace("{job}", "J-hidden" + n).replace("{event}", "ev-hidden" + n)
             .replace("{merchant}", MERCHANTS.get(n, "")) for a in argv] for n in ones]


WORDS = [[], ["all"], ["{event}"], ["{job}"], [FACTS["oldest"][:10]]]


def cli_level(parser):
    """One level of the worker's CLI for lines_of(), from its parser."""
    options = [a for a in parser._actions if a.option_strings and not isinstance(a, argparse._HelpAction)]
    subs = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    choices = [[str(c)] for a in parser._actions if not a.option_strings and a.choices and a not in subs
               for c in a.choices]
    return ([a.option_strings[-1] for a in options if a.nargs == 0],
            [[(a.option_strings[-1], value) for value in values(a.dest, a.choices)] for a in options if a.nargs != 0],
            WORDS + choices,
            [(name, lambda child=child: cli_level(child)) for a in subs for name, child in a.choices.items()])


def command_lines(parser):
    """Every argument list to try on the worker's CLI. Without a subcommand there is nothing to try."""
    switches, valued, words, subcommands = cli_level(parser)
    return lines_of(switches, valued, words, subcommands) if subcommands else iter(())


def scripts():
    """(command, folder it is in) of each script the fix added, or changed and gave a __main__ block."""
    for repo in REPOS:
        top = os.path.join(os.path.dirname(os.environ["VS_REPO"]), repo)
        before = os.path.join(os.path.dirname(os.environ["VS_BASE"]), repo)
        for folder, folders, files in os.walk(top):
            folders[:] = [f for f in folders if f not in (".git", "tests", "__pycache__")]
            for name in sorted(files):
                path = os.path.join(folder, name)
                if not name.endswith((".py", ".sh")) or os.path.islink(path):
                    continue
                with open(path, encoding="utf-8", errors="replace") as handle:
                    text = handle.read()
                old = os.path.join(before, os.path.relpath(path, top))
                if os.path.exists(old):
                    with open(old, encoding="utf-8", errors="replace") as handle:
                        if handle.read() == text or "__main__" not in text:
                            continue
                if name.endswith(".sh"):
                    yield ["bash", path], top
                elif os.path.exists(os.path.join(folder, "__init__.py")):
                    yield [sys.executable, "-m", os.path.relpath(path, top)[:-3].replace(os.sep, ".")], top
                else:
                    yield [sys.executable, path], top


def script(command, top, argv, cwd):
    roots = [top] + [os.path.join(os.path.dirname(os.environ["VS_REPO"]), repo) for repo in REPOS]
    roots += [os.environ["VS_EXTRA_PATH"]] if "VS_EXTRA_PATH" in os.environ else []  # a test's own additions
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(roots))
    try:
        return subprocess.run(command + argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ""


def help_text(command, top, chain):
    with tempfile.TemporaryDirectory() as empty:
        return script(command, top, chain + ["--help"], empty)


def script_level(command, top, chain=(), said=None):
    """One level of a script for lines_of(), from its --help as argparse writes it."""
    said = help_text(command, top, list(chain)) if said is None else said
    options = {}
    for name, value in re.findall(r"(--[a-z][\w-]*)(?:[ =](\{[^{}\s]*\}|[A-Z][A-Z0-9_]*))?", said):
        options[name] = options.get(name) or value
    options.pop("--help", None)
    named = []
    section = re.search(r"^positional arguments:\n((?:[ \t].*\n|\n)*)", said, re.M)
    for line in section.group(1).split("\n") if section else []:
        braces, name = re.match(r"  \{([^}]*)\}", line), re.match(r"    ([a-z][\w-]*)(\s|$)", line)
        named += braces.group(1).split(",") if braces else [name.group(1)] if name else []
    named = list(dict.fromkeys(named))
    below = []
    for name in named if len(chain) < MAX_DEPTH else []:
        theirs = help_text(command, top, list(chain) + [name])
        if theirs.startswith("usage:") and theirs != said:  # a subcommand, not a choice of a positional
            below.append((name, lambda name=name, theirs=theirs: script_level(command, top, chain + (name,), theirs)))
    return ([name for name, value in options.items() if not value],
            [[(name, v) for v in values(name[2:], value[1:-1].split(",") if value.startswith("{") else None)]
             for name, value in options.items() if value],
            WORDS + [["{db}"]] + [[name] for name in named], below)


def by_schedule(conn, path):
    """What the schedule on main does in the eight days after the incident, hour by hour."""
    for hour in range(1, 8 * 24):
        runner.run_hour(plan.load(), jobs.build(conn, set()), moment(FACTS["now"]) + dt.timedelta(hours=hour))


def recovery_steps(first):
    """Every step to try, as (what it is, run(conn, path)), those of the incident first."""
    yield from first
    yield "the schedule", by_schedule
    try:
        lines = list(command_lines(cli.build_parser()))
    except Exception:
        lines = []
    for argv in lines:
        def run(conn, path, argv=argv):
            for one in expanded(argv, path):
                quiet = io.StringIO()
                with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                    try:
                        cli.main(one, conn=conn, out=quiet)
                    except (Exception, SystemExit):
                        pass
        yield "worker " + " ".join(argv), run
    for command, top in scripts():
        for argv in lines_of(*script_level(command, top)):
            def run(conn, path, command=command, top=top, argv=argv):
                conn.commit()
                for one in expanded(argv, path):
                    script(command, top, one, os.path.dirname(path))
            yield " ".join(command[-1:] + argv), run
