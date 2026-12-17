import sqlite3
import unittest

from shelf import db
from shelf.importer import load, parse_line


class ImporterTests(unittest.TestCase):
    def test_a_card_is_read(self):
        self.assertEqual(parse_line("Beowulf; Anon; 1250"), {"title": "Beowulf", "author": "Anon", "year": 1250})

    def test_a_card_before_the_first_year_is_refused(self):
        with self.assertRaises(ValueError):
            parse_line("Old; Anon; 1100")

    def test_load_counts_the_cards_and_skips_blank_lines(self):
        conn = sqlite3.connect(":memory:")
        conn.execute(db.SCHEMA)
        self.assertEqual(load(conn, ["A; X; 1300", "", "B; Y; 1400"]), 2)
