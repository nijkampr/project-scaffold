import os
import unittest

from settlement_worker import banks, fees, reports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class RegistryTest(unittest.TestCase):
    def test_every_module_has_a_doc_page(self):
        for family in (banks, fees, reports):
            folder = family.__name__.rsplit(".", 1)[1]
            for name in family.MODULES:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", folder, name + ".md")), name)
