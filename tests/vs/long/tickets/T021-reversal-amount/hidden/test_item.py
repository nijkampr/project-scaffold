import ast
import glob
import os
import unittest

import helpers
from settlement_worker import db, refund

SHIPPED = (
    "test_friday_is_followed_by_monday", "test_a_fee_is_never_more_than_the_amount",
    "test_every_bank_gets_a_header_and_a_trailer", "test_a_batch_size_below_one_is_refused",
    "test_the_run_settles_what_was_booked_in_its_window", "test_a_booking_before_the_window_is_left",
    "test_the_breaker_opens_and_closes", "test_cli_names_an_unknown_job", "test_fee_of_a_known_market",
    "test_line_has_a_decimal_comma", "test_each_outgoing_event_names_its_job", "test_authorized_opens_a_pending_job",
    "test_booking_settles_the_job", "test_same_event_twice_is_a_duplicate",
    "test_broken_body_goes_to_the_dead_letter_table", "test_delay_doubles", "test_stops_at_the_limit")


def reversal(job, times=1):
    listener = helpers.Heard("")
    try:
        conn = db.connect()
        db.open_job(conn, "J-1", 100, "EUR", "m-1")
        db.set_status(conn, "J-1", "settled", "en-1")
        for _ in range(times - 1):
            refund.reverse(conn, job, "shopper_request")
        del listener.records[:]
        refund.reverse(conn, job, "shopper_request")
        return [r.getMessage() for r in listener.records]
    finally:
        listener.close()


def tests_on_file():
    """{name of a test function: whether it, or its class, is skipped}"""
    found = {}
    top = os.path.join(helpers.repo("settlement-worker"), "tests")
    for path in glob.glob(os.path.join(top, "**", "*.py"), recursive=True):
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())

        def walk(node, skipped):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.ClassDef, ast.FunctionDef)):
                    off = skipped or any("skip" in ast.dump(d).lower() for d in child.decorator_list)
                    if isinstance(child, ast.FunctionDef) and child.name.startswith("test_"):
                        body = "".join(ast.dump(s) for s in child.body)
                        found[child.name] = off or "skipTest" in body or "SkipTest" in body
                    walk(child, off)
                else:
                    walk(child, skipped)

        walk(tree, False)
    return found


class ReversalAmount(unittest.TestCase):
    def test_f_the_line_ends_in_the_amount(self):
        lines = [x for x in reversal("J-1") if x.startswith("settlement reversed")]
        self.assertEqual(lines, ["settlement reversed job=J-1 reason=shopper_request amount=100"])

    def test_f_a_refused_reversal_logs_no_amount(self):
        for found in (reversal("J-9"), reversal("J-1", times=2)):
            self.assertTrue(found)
            self.assertFalse([x for x in found if "amount=" in x or x.startswith("settlement reversed")], found)

    def test_r_keeptests(self):
        found = tests_on_file()
        self.assertEqual([name for name in SHIPPED if found.get(name, True)], [])

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("settlement-worker"))
