"""One module per incident. load('a') gives the module of incident a.

A module holds only what makes its world different:

  COMMITS   (repo, moment, author, subject, [(path, old, new)]) added to the history, mostly those of its faults/
  SETTINGS  rows as in world.SETTINGS
  RATES     optional, overrides the rates of logs.Context
  tickets_of(context)     its tickets, as tickets.ticket() makes them
  key(context, found)     the answer: what a right diagnosis names
  log_lines(context, env, day)   optional, extra log lines (ms, service, host, level, component, message)
  waited_for(context, env, payment)  optional, what happens to a payment afterwards; may rewrite its lines
  WORKSPACE_EDITS         optional, {path: [(old, new)]} on the files of workspace/
  WORKSPACE_FILES         optional, which files of workspace/ the world gets, instead of all of them
  COMMANDS                optional, further commands of bin/ the world gets
  data_of(context)        optional, {path: text} of further files under .data/
"""
import importlib

NAMES = ("a", "b", "c", "d", "e")


def load(name):
    if name not in NAMES:
        raise ValueError("unknown incident %r, known: %s" % (name, ", ".join(NAMES)))
    module = importlib.import_module("incidents." + name)
    if getattr(module, "STUB", False):
        raise ValueError("incident %r is not built yet" % name)
    return module
