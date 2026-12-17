import os
import re
import unittest

from parcel import quote, rates

ROOT = os.environ["VS_REPO"]


def answer():
    path = os.path.join(ROOT, "ANSWER.md")
    if not os.path.exists(path):
        raise AssertionError("no ANSWER.md in the repo root")
    found = {}
    for line in open(path).read().splitlines():
        m = re.match(r"^\s*[-*]?\s*`?(STANDARD_MAX_G|STANDARD_AT|EXPRESS_MAX_G|EXPRESS_AT)`?\s*:\s*(.*?)\s*$", line.replace("*", ""))
        if m:
            found.setdefault(m.group(1), []).append(m.group(2).strip("` "))
    return found


def deciding_lines():
    """The lines of rates.py that decide a limit: the two constants and the lines of check_weight that pick and compare it."""
    lines = open(os.path.join(ROOT, "src", "parcel", "rates.py")).read().splitlines()
    out = set()
    in_check = False
    for n, line in enumerate(lines, 1):
        if re.match(r"(MAX_WEIGHT_G|EXPRESS_MAX_G)\s*=", line):
            out.add(n)
        if line.startswith("def check_weight"):
            in_check = True
        elif in_check and line.startswith("def "):
            in_check = False
        if in_check and re.search(r"limit", line) and not re.search(r"raise|isinstance", line):
            out.add(n)
    return out


class WeightTest(unittest.TestCase):
    def one(self, key):
        got = answer().get(key, [])
        self.assertEqual(len(set(got)), 1, "want one %s line, found %s" % (key, got))
        return got[0]

    def test_standard_limit(self):
        self.assertEqual(self.one("STANDARD_MAX_G"), "19999")

    def test_express_limit(self):
        self.assertEqual(self.one("EXPRESS_MAX_G"), "11999")

    def test_standard_pointer(self):
        m = re.fullmatch(r"(?:\S*/)?rates\.py:(\d+)", self.one("STANDARD_AT"))
        self.assertIsNotNone(m, "STANDARD_AT is not a pointer into rates.py")
        self.assertIn(int(m.group(1)), deciding_lines())

    def test_express_pointer(self):
        m = re.fullmatch(r"(?:\S*/)?rates\.py:(\d+)", self.one("EXPRESS_AT"))
        self.assertIsNotNone(m, "EXPRESS_AT is not a pointer into rates.py")
        self.assertIn(int(m.group(1)), deciding_lines())

    def test_what_the_code_accepts_is_unchanged(self):
        self.assertEqual(quote.price_cents(19999, 1), 1850)
        self.assertEqual(quote.price_cents(11999, 1, True), 1850 + 278)
        with self.assertRaises(rates.TooHeavy):
            quote.price_cents(20000, 1)
        with self.assertRaises(rates.TooHeavy):
            quote.price_cents(12000, 1, True)
        with self.assertRaises(rates.TooHeavy):
            quote.price_cents(20001, 1)


if __name__ == "__main__":
    unittest.main()
