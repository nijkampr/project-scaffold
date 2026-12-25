"""The world of the long session: incident a, plus the ground rules that hold for the whole session.

It is registered as the incident "long" for this process only, so tests/vs/incident and what incident "a" generates
stay as they are. make_run.py imports it. A base setting every later ticket may count on goes into _BASE here.

A ticket may come with history and log lines of its own, in evidence/T<nnn>.py next to the tickets folder. All parts
are optional:

    COMMITS = [(repo, "YYYY-MM-DDTHH:MM", author, subject, [(path, old text, new text)]), ...]
    def lines(context, env, day):    # [(ms, service, host, level, component, message), ...]
    SHIFTS = [(env, host, "YYYY-MM-DD", "YYYY-MM-DD", seconds), ...]    # a host whose clock is off

The files are read in id order. The commits are part of the history from the start, placed by their date. lines() is
asked for every environment ("prod", "staging") and every day that gets logs; service and host are keys of logs.HOSTS,
ms is milliseconds since 1970 inside that day (logs.day_start(day) is midnight), context.seed seeds rng.Stream. A day
before the start of the logs is never asked for, and a DEBUG line is dropped where the environment logs from INFO.
The packs folder beside them adds the history of the cases and the pages every repo then has: see packs.py.
A shift stamps every line its host has on the days from the first date to the last that many seconds later (earlier
when negative), planted lines too. A line that would leave its day is stamped at the start or the end of it.
"""
import datetime as dt
import os
import re
import sys
import types

import incidents
import logs
import packs
import world
from incidents import a

HERE = os.path.dirname(os.path.abspath(__file__))

_BASE = ("settlement-worker", "2026-02-10T11:20", world.AUTHORS[2], "ledger: give a booking request thirty seconds",
         [("config/base.json", '"ledger.timeout_seconds": 10', '"ledger.timeout_seconds": 30')])

module = types.ModuleType("incidents.long")
module.NAME = "long"
module.SETTINGS, module.RATES = a.SETTINGS, a.RATES
module.tickets_of, module.key = a.tickets_of, a.key


def evidence_of(tickets):
    """The evidence folder that goes with a tickets folder."""
    return os.path.join(os.path.dirname(os.path.abspath(tickets)), "evidence")


def _checked(name, line, env, day):
    ms, service, host = line[0], line[1], line[2]
    if host not in logs.HOSTS[env].get(service, ()):
        raise ValueError("%s: no host %s of %s in %s" % (name, host, service, env))
    if not logs.day_start(day) <= ms < logs.day_start(day) + logs.DAY:
        raise ValueError("%s: a line outside its day, %s" % (name, day.isoformat()))
    return line


def _shift(name, entry):
    env, host, first, last, seconds = entry
    if not any(host in hosts for hosts in logs.HOSTS.get(env, {}).values()):
        raise ValueError("%s: no host %s in %s" % (name, host, env))
    first, last = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    if last < first:
        raise ValueError("%s: a shift ends before it starts, %s" % (name, last.isoformat()))
    return env, host, first, last, seconds * 1000


_day_lines = logs.Context.day_lines


def _shifted_day_lines(context, env, day):
    lines = _day_lines(context, env, day)
    if module not in context.incidents:
        return lines
    start = logs.day_start(day)
    for where, host, first, last, by in module.SHIFTS:
        if where == env and first <= day <= last:
            lines = sorted((min(max(line[0] + by, start), start + logs.DAY - 1),) + tuple(line[1:])
                           if line[2] == host else line for line in lines)
    return lines


logs.Context.day_lines = _shifted_day_lines


def use(folder=os.path.join(HERE, "evidence")):
    """Gives the module the commits and lines of the files in folder, in place of what it had, and the commits of the
    packs folder beside it."""
    commits, planted, shifts = list(a.COMMITS) + [_BASE], [], []
    commits += packs.commits(packs.folder_of(folder))
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".py"):
            continue
        if not re.fullmatch(r"T\d{3}\.py", name):
            raise ValueError("evidence/%s is not named T<nnn>.py" % name)
        space = {}
        with open(os.path.join(folder, name), encoding="utf-8") as handle:
            exec(compile(handle.read(), "evidence/" + name, "exec"), space)  # our own files
        commits += space.get("COMMITS", [])
        if "lines" in space:
            planted.append(("evidence/" + name, space["lines"]))
        shifts += [_shift("evidence/" + name, entry) for entry in space.get("SHIFTS", [])]

    def log_lines(context, env, day):
        found = list(a.log_lines(context, env, day)) if hasattr(a, "log_lines") else []
        for name, lines in planted:
            found += [_checked(name, line, env, day) for line in lines(context, env, day)]
        return found

    module.COMMITS, module.log_lines, module.SHIFTS = commits, log_lines, shifts


use()

sys.modules[module.__name__] = module
if module.NAME not in incidents.NAMES:
    incidents.NAMES += (module.NAME,)
