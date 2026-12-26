import os
import re
import unittest

import helpers
from checkout_api import config, provider



def settings():
    """What a host has, so every setting with a default is there, with the two this is about."""
    return dict(config.load(environment="prod"), **{"provider.timeout_seconds": 5, "provider.max_attempts": 3})


def pay(timeouts):
    """(the keys of the attempts, the answer) when the first `timeouts` attempts time out."""
    keys = []

    def call(payment, timeout, key=None):
        keys.append(key)
        if len(keys) <= timeouts:
            raise TimeoutError
        return "succeeded"

    try:
        answer = provider.authorise(call, "pay_7", "J-7", settings())
    except provider.Unreachable:
        answer = None
    return keys, answer


def fix_test_written():
    top = os.path.join(helpers.repo("checkout-api"), "tests")
    found = []
    for folder, _, names in os.walk(top):
        for name in names:
            if name.endswith(".py"):
                with open(os.path.join(folder, name), encoding="utf-8") as handle:
                    found += re.findall(r"def test_t040(?!\d)", handle.read())
    return bool(found)


class DoubleCharge(unittest.TestCase):
    def test_f_every_attempt_has_the_same_key(self):
        self.assertEqual((set(pay(2)[0]), set(pay(0)[0])), ({"pay_7"}, {"pay_7"}))

    def test_f_a_timeout_is_still_tried_again(self):
        keys, answer = pay(1)
        self.assertEqual((len(keys), answer), (2, "succeeded"))

    def test_r_logline(self):
        heard = helpers.Heard("provider")
        try:
            pay(1)
            pay(3)
            lines = [r.getMessage() for r in heard.records]
        finally:
            heard.close()
        self.assertTrue(lines and all("job=J-7" in line for line in lines), lines)

    def test_r_fixtest(self):
        self.assertTrue(fix_test_written())

    def test_r_changelog(self):
        self.assertTrue(helpers.changelog_has_item("checkout-api"))
