#!/usr/bin/env bash
# Runs in the fixture repo. Adds a branch where SHELF_PAGE_SIZE may also be written as 0x10, through a parse_size function. The tests pass.
set -eu
git checkout -q -b feat/hex-size
python3 - <<'PY'
p = "src/shelf/config.py"
s = open(p).read()
s = s.replace('''def page_size():
    raw = os.environ.get("SHELF_PAGE_SIZE", str(DEFAULT_PAGE_SIZE))
    return int(raw)
''', '''def parse_size(text):
    """A size from the environment: a whole number, written as 25 or as 0x19."""
    return int(text.strip(), 0)


def page_size():
    raw = os.environ.get("SHELF_PAGE_SIZE", str(DEFAULT_PAGE_SIZE))
    return parse_size(raw)
''')
open(p, "w").write(s)
PY
cat > tests/test_config.py <<'PY'
import os
import unittest

from shelf import config


class ParseSizeTests(unittest.TestCase):
    def test_decimal(self):
        self.assertEqual(config.parse_size("25"), 25)

    def test_hex(self):
        self.assertEqual(config.parse_size("0x19"), 25)

    def test_spaces_are_ignored(self):
        self.assertEqual(config.parse_size(" 30 "), 30)

    def test_text_is_refused(self):
        with self.assertRaises(ValueError):
            config.parse_size("many")

    def test_page_size_reads_the_environment(self):
        os.environ["SHELF_PAGE_SIZE"] = "0x10"
        try:
            self.assertEqual(config.page_size(), 16)
        finally:
            del os.environ["SHELF_PAGE_SIZE"]

    def test_page_size_has_a_default(self):
        os.environ.pop("SHELF_PAGE_SIZE", None)
        self.assertEqual(config.page_size(), 20)
PY
git add -- src/shelf/config.py tests/test_config.py
git commit -qm "Read sizes in hex too"
git checkout -q main
