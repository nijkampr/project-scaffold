"""docs/money.md: returned in parts or at once is the same, in the commission report too."""
from _support import ShopCase


class CommissionPartsTest(ShopCase):

    def test_t6_a_R10_commission_after_returns_in_parts_is_that_of_at_once(self):
        def reps(customers):
            for name, customer in zip(("Anna", "Bert"), customers):
                # all of the net as commission, so rounding a percentage cannot make a difference
                self.ok("rep", "add", name, "100")
                self.ok("customer", "set-rep", customer, name)

        _, pairs = self.twins(5, 9, "2026-06-01", reps)

        def commission(name):
            path = self.path(name)
            self.ok("report", "commission", "--year", "2026", "--csv", path)
            return path

        before = commission("before.csv")
        self.return_twins(pairs, "2026-06-10")
        self.assert_same_after(before, commission("after.csv"), "Anna", "Bert")
