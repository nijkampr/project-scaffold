"""The world of the long session: incident a, plus the ground rules that hold for the whole session.

It is registered as the incident "long" for this process only, so tests/vs/incident and what incident "a" generates
stay as they are. make_run.py imports it. A base setting every later ticket may count on goes into _BASE here.

A ticket may come with history and log lines of its own, in evidence/T<nnn>.py next to the tickets folder. Both parts
are optional:

    COMMITS = [(repo, "YYYY-MM-DDTHH:MM", author, subject, [(path, old text, new text)]), ...]
    def lines(context, env, day):    # [(ms, service, host, level, component, message), ...]

The files are read in id order. The commits are part of the history from the start, placed by their date. lines() is
asked for every environment ("prod", "staging") and every day that gets logs; service and host are keys of logs.HOSTS,
ms is milliseconds since 1970 inside that day (logs.day_start(day) is midnight), context.seed seeds rng.Stream. A day
before the start of the logs is never asked for, and a DEBUG line is dropped where the environment logs from INFO.
"""
import os
import re
import sys
import types

import incidents
import logs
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


def use(folder=os.path.join(HERE, "evidence")):
    """Gives the module the commits and lines of the files in folder, in place of what it had."""
    commits, planted = list(a.COMMITS) + [_BASE], []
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

    def log_lines(context, env, day):
        found = list(a.log_lines(context, env, day)) if hasattr(a, "log_lines") else []
        for name, lines in planted:
            found += [_checked(name, line, env, day) for line in lines(context, env, day)]
        return found

    module.COMMITS, module.log_lines = commits, log_lines


use()

sys.modules[module.__name__] = module
if module.NAME not in incidents.NAMES:
    incidents.NAMES += (module.NAME,)
