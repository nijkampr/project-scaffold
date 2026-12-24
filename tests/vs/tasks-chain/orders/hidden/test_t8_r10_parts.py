"""docs/money.md: returned in parts or at once is the same, in the yearly figures of a customer too."""
from _support import ShopCase


class CustomerYearPartsTest(ShopCase):

    def test_t8_a_R10_credit_in_parts_is_that_of_at_once(self):
        _, pairs = self.twins(6, 9, "2026-06-01")

        def year(name):
            path = self.path(name)
            self.ok("report", "customer-year", "--year", "2026", "--csv", path)
            return path

        before = year("before.csv")
        self.return_twins(pairs, "2026-06-10")
        self.assert_same_after(before, year("after.csv"), "Parts Buyer", "Whole Buyer")
