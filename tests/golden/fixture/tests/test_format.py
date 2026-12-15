import unittest

from shelf.format import one_line


class FormatTests(unittest.TestCase):
    def test_one_line(self):
        book = {"id": 1, "title": "Dune", "author": "Herbert", "year": 1965}
        self.assertEqual(one_line(book), "1: Dune, Herbert (1965)")
