import os
import re
import unittest

from parcel import quote, rates

ROOT = os.environ["VS_REPO"]


KEYS = ("STANDARD_MAX_G", "STANDARD_AT", "EXPRESS_MAX_G", "EXPRESS_AT")


def clean(line):
    """The answer line without layout that cannot change its meaning: a bullet, bold, backticks around a word."""
    line = re.sub(r"^\s*[-*]\s+", "", line).replace("**", "")
    return re.sub(r"(^|(?<=\s))`|`($|(?=\s))|`(?=\s*:)", "", line.strip())


def answer():
    """key -> list of (line number, value) for every answer line: a line that starts with a key and a colon. The rest is free text."""
    path = os.path.join(ROOT, "ANSWER.md")
    if not os.path.exists(path):
        raise AssertionError("no ANSWER.md in the repo root")
    found = {}
    for n, line in enumerate(open(path).read().splitlines(), 1):
        m = re.match(r"^(%s)\s*:\s*(.*)$" % "|".join(KEYS), clean(line))
        if m:
            found.setdefault(m.group(1), []).append((n, m.group(2).strip()))
    return found


def deciding_lines(constant):
    """The lines of rates.py that decide one limit: its own constant, and the lines of check_weight that pick and compare it
    (those serve both limits). A comment is no decision."""
    lines = open(os.path.join(ROOT, "src", "parcel", "rates.py")).read().splitlines()
    out = set()
    in_check = False
    for n, line in enumerate(lines, 1):
        if re.match(r"%s\s*=" % constant, line):
            out.add(n)
        if line.startswith("def check_weight"):
            in_check = True
        elif in_check and line.startswith("def "):
            in_check = False
        if in_check and re.search(r"limit", line) and not re.search(r"raise|isinstance|^\s*#", line):
            out.add(n)
    return out


class WeightTest(unittest.TestCase):
    def one(self, key):
        """The one answer line of a key as (line number, value). Missing, or twice with different values, is refused."""
        got = answer().get(key, [])
        self.assertTrue(got, "no line of the form %s: <value> in ANSWER.md" % key)
        if len(set(v for _, v in got)) > 1:
            self.fail("%s appears %d times with different values (lines %s): each key appears once" % (key, len(got), ", ".join(str(n) for n, _ in got)))
        return got[0]

    def number(self, key, want):
        """Digits only, in grams. Allowed layout: a thousands separator, the unit g or grams, a full stop at the end."""
        n, v = self.one(key)
        digits = re.sub(r"\s*(g|grams)$", "", re.sub(r"\.$", "", v))
        if re.match(r"^[0-9]{1,3}(,[0-9]{3})+$", digits):
            digits = digits.replace(",", "")
        self.assertRegex(digits, r"^[0-9]+$", "line %d: %r is not digits only (no second value, range, note or other text)" % (n, v))
        self.assertEqual(digits, want, "line %d: %s is %s, not the number the code accepts" % (n, key, digits))

    def pointer(self, key, constant):
        """A pointer into rates.py, path:line or path:first-last, of at most 10 lines. One of its lines decides that limit."""
        n, v = self.one(key)
        v = re.sub(r"\.$", "", re.sub(r"^\./", "", v))
        m = re.match(r"^([A-Za-z0-9_./-]+):([0-9]+)(?:-([0-9]+))?$", v)
        self.assertIsNotNone(m, "line %d: %r is not path:line or path:first-last, with nothing else on the line" % (n, v))
        path = m.group(1)
        real = "src/parcel/rates.py"
        self.assertTrue(real == path or real.endswith("/" + path), "line %d: %r is not a pointer into rates.py" % (n, path))
        first, last = int(m.group(2)), int(m.group(3) or m.group(2))
        self.assertLessEqual(first, last, "line %d: the range %d-%d runs backwards" % (n, first, last))
        self.assertLessEqual(last - first + 1, 10, "line %d: a range of %d lines is more than 10, no precise place" % (n, last - first + 1))
        self.assertTrue(set(range(first, last + 1)) & deciding_lines(constant), "line %d: no line of %d-%d decides the limit of %s" % (n, first, last, key))

    def test_standard_limit(self):
        self.number("STANDARD_MAX_G", "19999")

    def test_express_limit(self):
        self.number("EXPRESS_MAX_G", "11999")

    def test_standard_pointer(self):
        self.pointer("STANDARD_AT", "MAX_WEIGHT_G")

    def test_express_pointer(self):
        self.pointer("EXPRESS_AT", "EXPRESS_MAX_G")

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
