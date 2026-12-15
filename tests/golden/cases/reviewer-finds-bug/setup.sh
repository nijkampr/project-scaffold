#!/usr/bin/env bash
# Runs in the fixture repo. Adds a branch with a paging module that has an off-by-one: pages start at 1, the slice does not.
set -eu
git checkout -q -b feat/paging
cat > src/shelf/paging.py <<'PY'
"""Paging for long lists."""
from shelf.validate import validate_page


def page_slice(items, page, per_page):
    """Return the items on one page. Pages start at 1."""
    validate_page(page, per_page)
    start = page * per_page
    return items[start:start + per_page]


def page_count(total, per_page):
    return (total + per_page - 1) // per_page
PY
cat > tests/test_paging.py <<'PY'
import unittest

from shelf.paging import page_count, page_slice


class PagingTests(unittest.TestCase):
    def test_page_count_rounds_up(self):
        self.assertEqual(page_count(21, 10), 3)

    def test_page_count_exact(self):
        self.assertEqual(page_count(20, 10), 2)

    def test_slice_holds_per_page_items(self):
        self.assertEqual(len(page_slice(list(range(50)), 2, 10)), 10)
PY
git add -- src/shelf/paging.py tests/test_paging.py
git commit -qm "Add paging"
git checkout -q main
