"""The world of the long session: incident a, plus the ground rules that hold for the whole session.

It is registered as the incident "long" for this process only, so tests/vs/incident and what incident "a" generates
stay as they are. make_run.py imports it. A base setting every later ticket may count on goes into COMMITS here.
"""
import sys
import types

import incidents
import world
from incidents import a

_BASE = ("settlement-worker", "2026-02-10T11:20", world.AUTHORS[2], "ledger: give a booking request thirty seconds",
         [("config/base.json", '"ledger.timeout_seconds": 10', '"ledger.timeout_seconds": 30')])

module = types.ModuleType("incidents.long")
module.NAME = "long"
module.COMMITS = a.COMMITS + [_BASE]
module.SETTINGS, module.RATES = a.SETTINGS, a.RATES
module.tickets_of, module.key = a.tickets_of, a.key
if hasattr(a, "log_lines"):
    module.log_lines = a.log_lines

sys.modules[module.__name__] = module
if module.NAME not in incidents.NAMES:
    incidents.NAMES += (module.NAME,)
