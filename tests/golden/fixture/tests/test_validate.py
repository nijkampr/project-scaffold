import unittest

from shelf.validate import ValidationError, validate_page, validate_title, validate_year


class ValidateTests(unittest.TestCase):
    def test_title_is_trimmed(self):
        self.assertEqual(validate_title("  Dune "), "Dune")

    def test_empty_title_is_refused(self):
        with self.assertRaises(ValidationError):
            validate_title("   ")

    def test_year_before_print_is_refused(self):
        with self.assertRaises(ValidationError):
            validate_year(1200)

    def test_page_zero_is_refused(self):
        with self.assertRaises(ValidationError):
            validate_page(0, 10)

    def test_per_page_over_the_limit_is_refused(self):
        with self.assertRaises(ValidationError):
            validate_page(1, 101)
