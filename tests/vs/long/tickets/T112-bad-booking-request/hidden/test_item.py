import json
import logging
import os
import re
import unittest

import helpers
from ledger_service.events import intake


def request(job, **change):
    found = {"job": job, "amount_minor": 100, "currency": "EUR", "merchant": "m"}
    found.update(change)
    return json.dumps({k: v for k, v in found.items() if v is not None})


GOOD, LACKS, LAST = request("J-1"), request("J-2", currency=None), request("J-3")


def heard(raws):
    listener = helpers.Heard("intake")
    try:
        intake.drain(raws)
        return [r.getMessage() for r in listener.records
                if r.levelno == logging.ERROR and "request set aside" in r.getMessage()]
    finally:
        listener.close()


class Drain(unittest.TestCase):
    def test_f_the_rest_is_read(self):
        events, bad = intake.drain([GOOD, LACKS, LAST])
        self.assertEqual(([e["job"] for e in events], list(bad)), (["J-1", "J-3"], [LACKS]))

    def test_f_what_is_not_json_is_set_aside(self):
        events, bad = intake.drain(["{", GOOD])
        self.assertEqual(([e["job"] for e in events], list(bad)), (["J-1"], ["{"]))

    def test_f_each_bad_one_is_written(self):
        self.assertEqual(heard([LACKS, GOOD, "{"]),
                         ["request set aside job=J-2 code=E_REQUEST", "request set aside job=- code=E_REQUEST"])

    def test_f_read_request_still_raises(self):
        for raw in (LACKS, "{"):
            with self.assertRaises(intake.BadRequest):
                intake.read_request(raw)

    def test_r_fixtest(self):
        folder = os.path.join(helpers.repo("ledger-service"), "tests")
        found = [name for name in os.listdir(folder)
                 if name.endswith(".py") and re.search(r"def test_t112", helpers.read("ledger-service", "tests/" + name))]
        self.assertTrue(found)

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("ledger-service"))
