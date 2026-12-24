"""docs/money.md: returned in parts or at once is the same, in the margin report too."""
from _support import ShopCase


class MarginPartsTest(ShopCase):

    def test_t3_a_R10_margin_of_goods_returned_in_parts_is_that_of_at_once(self):
        _, pairs = self.twins(4, 9, "2026-06-01")

        def margin(name):
            path = self.path(name)
            self.ok("report", "margin", "--from", "2026-06-01", "--to", "2026-06-30", "--csv", path)
            return path

        before = margin("before.csv")
        self.return_twins(pairs, "2026-06-10")
        after = margin("after.csv")
        for pair in pairs:
            # no supplier invoice, so no cost: only the sales value can differ
            self.assert_same_after(before, after, pair[6], pair[7])
