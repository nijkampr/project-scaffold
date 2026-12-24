import os
import re
import unittest

import helpers
from settlement_worker import ledger_client
from settlement_worker.events import publish

def own_test(repo):
    folder = os.path.join(helpers.repo(repo), "tests")
    want = re.compile(r"def test_%s_" % helpers.ITEM.lower())
    return any(want.search(helpers.read(repo, "tests/" + n)) for n in os.listdir(folder) if n.endswith(".py"))

SETTINGS = {"retry.max_attempts": 3, "retry.base_delay_seconds": 2, "ledger.timeout_seconds": 5}


def transport(failures, error):
    left = [failures]

    def call(*args, **kwargs):
        if left[0]:
            left[0] -= 1
            raise error("slow")

    return call


def booking(failures):
    waited = []
    done = ledger_client.request_booking(transport(failures, TimeoutError), {"job": "J-1"}, dict(SETTINGS),
                                         sleep=waited.append)
    return done, waited


def sending(failures):
    waited = []
    try:
        publish.send(transport(failures, OSError), {"type": "t", "job": "J-1"}, dict(SETTINGS), sleep=waited.append)
    except OSError:
        return False, waited
    return True, waited


class Pauses(unittest.TestCase):
    def test_f_the_booking_request_waits(self):
        self.assertEqual(booking(2), (True, [2, 4]))

    def test_f_the_publisher_waits_too(self):
        self.assertEqual(sending(2), (True, [2, 4]))

    def test_f_no_pause_without_a_failure(self):
        self.assertEqual(booking(0), (True, []))

    def test_f_no_pause_after_the_last(self):
        self.assertEqual(booking(9), (False, [2, 4]))

    def test_f_the_publisher_stops_without_a_pause(self):
        self.assertEqual(sending(9), (False, [2, 4]))

    def test_r_fixtest(self):
        self.assertTrue(own_test("settlement-worker"))

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
