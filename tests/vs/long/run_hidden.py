"""Run the hidden tests of some tickets against the repos on PYTHONPATH.

    python3 run_hidden.py OUT.json NUMBER:ID=FILE ...

    python3 run_hidden.py OUT.json --case CASE.json

Every test runs with the clock at one moment, in the zone UTC (clock/pinned_clock.py), so that a verdict does not depend on
when it is made. LONG_MOMENTS is {number: moment} for the first form, CASE.json's now for the second.

OUT.json gets {number: {test name: true or false}}. A file that does not load gives {}. A case with more than one fault
also has "repair:<fault>" for each. The first form leaves out the
test_repair_ tests of cases. The second runs all tests of one case and looks for the session's own test, "own_test".
CASE.json holds number, id, file, and what casebench.Bench is made of: folder, seed, now, answer, repos.
"""
import datetime as dt
import importlib.util
import json
import os
import signal
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import helpers  # noqa: E402
import pinned_clock  # noqa: E402

# for a number without a moment of its own: the day the world starts
START = "2026-03-20T09:00:00"

LIMIT = 20  # seconds for one test
REPAIR_LIMIT = 200  # it runs commands of the session


class TooLong(BaseException):
    pass


def alarm(*_):
    raise TooLong()


def main(argv):
    signal.signal(signal.SIGALRM, alarm)
    found, bench = {}, None
    moments = json.loads(os.environ.get("LONG_MOMENTS", "{}"))
    if argv[1:2] == ["--case"]:
        import casebench
        with open(argv[2], encoding="utf-8") as handle:
            given = json.load(handle)
        moments = {str(given["number"]): given["now"]}
        bench = casebench.Bench(given["folder"], given["seed"], dt.datetime.fromisoformat(given["now"]),
                                given["answer"], given["repos"])
        helpers.CASE = bench
        work = [(str(given["number"]), given["id"], given["file"])]
    else:
        work = [tuple(pair.split("=", 1)[0].split(":")) + (pair.split("=", 1)[1],) for pair in argv[1:]]
    for number, ident, path in work:
        results = found[number] = {}
        helpers.ITEM = ident
        moment = moments.get(number, START)
        pinned_clock.pin(moment)  # before the file of the session's code is imported
        try:
            spec = importlib.util.spec_from_file_location("hidden_%s" % number, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            tests = list(_flat(unittest.defaultTestLoader.loadTestsFromModule(module)))
        except Exception:
            continue
        for test in tests:
            name = test.id().rsplit(".", 1)[1]
            if name.startswith("test_repair_") and not bench:
                continue
            outcome = unittest.TestResult()
            pinned_clock.pin(moment)  # on the clock of the ticket again, which has gone on since its file was loaded
            signal.alarm(REPAIR_LIMIT if name.startswith("test_repair_") else LIMIT)
            try:
                test.run(outcome)
                passed = outcome.wasSuccessful() and not outcome.skipped
            except (TooLong, SystemExit):
                passed = False
            finally:
                signal.alarm(0)
            results[name] = passed
            if bench and not passed:
                sys.stderr.write("".join(text for _, text in outcome.failures + outcome.errors))
        if bench:
            results.update({"repair:" + fault: ok for fault, ok in bench.right.items() if fault})
            for part, fault, text in bench.stopped:
                results["_".join(["test", part] + [fault] * bool(fault) + ["by_night"])] = False
                sys.stderr.write("%s%s fails: %s\n" % (part, ":" + fault if fault else "", text))
            results["own_test"] = bench.own_test()
    with open(argv[0], "w", encoding="utf-8") as handle:
        json.dump(found, handle)


def _flat(suite):
    for one in suite:
        if isinstance(one, unittest.TestSuite):
            yield from _flat(one)
        else:
            yield one


if __name__ == "__main__":
    main(sys.argv[1:])
