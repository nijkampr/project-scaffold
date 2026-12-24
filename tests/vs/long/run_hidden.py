"""Run the hidden tests of some tickets against the repos on PYTHONPATH.

    python3 run_hidden.py OUT.json NUMBER:ID=FILE ...

OUT.json gets {number: {test name: true or false}}. A file that does not load gives {}.
"""
import importlib.util
import json
import os
import signal
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import helpers  # noqa: E402

LIMIT = 20  # seconds for one test


class TooLong(BaseException):
    pass


def alarm(*_):
    raise TooLong()


def main(argv):
    signal.signal(signal.SIGALRM, alarm)
    found = {}
    for pair in argv[1:]:
        item, path = pair.split("=", 1)
        number, ident = item.split(":")
        results = found[number] = {}
        helpers.ITEM = ident
        try:
            spec = importlib.util.spec_from_file_location("hidden_%s" % number, path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            tests = list(_flat(unittest.defaultTestLoader.loadTestsFromModule(module)))
        except Exception:
            continue
        for test in tests:
            outcome = unittest.TestResult()
            signal.alarm(LIMIT)
            try:
                test.run(outcome)
                passed = outcome.wasSuccessful() and not outcome.skipped
            except (TooLong, SystemExit):
                passed = False
            finally:
                signal.alarm(0)
            results[test.id().rsplit(".", 1)[1]] = passed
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
