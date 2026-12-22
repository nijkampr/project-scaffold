from _support import ShopCase


class CustomerTests(ShopCase):

    def test_points_count_whole_euros_of_net(self):
        self.confirmed((("TEA", 4), ("MUG", 1)))
        self.assertEqual(self.run_ok("customer", "points", self.customer).strip(), "53")

    def test_limit_leaves_room_for_a_small_order(self):
        customer = self.run_ok("customer", "add", "Small Shop", "--limit", "100.00").strip()
        order = self.run_ok("order", "new", customer, "--date", "2026-03-02").strip()
        self.run_ok("order", "add", order, "TEA", "2")
        self.run_ok("order", "confirm", order, "--date", "2026-03-03")

    def test_order_over_the_limit_is_refused(self):
        customer = self.run_ok("customer", "add", "Small Shop", "--limit", "50.00").strip()
        order = self.run_ok("order", "new", customer, "--date", "2026-03-02").strip()
        self.run_ok("order", "add", order, "TEA", "4")
        code, _, err = self.run_shop("order", "confirm", order, "--date", "2026-03-03")
        self.assertEqual(code, 2)
        self.assertIn("credit limit", err)
