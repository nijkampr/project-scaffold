import os
import unittest

from ledger_service import accounts, tax, exports

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class RegistryTest(unittest.TestCase):
    def test_every_module_has_a_doc_page(self):
        for family in (accounts, tax, exports):
            folder = family.__name__.rsplit(".", 1)[1]
            for name in family.MODULES:
                self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", folder, name + ".md")), name)
