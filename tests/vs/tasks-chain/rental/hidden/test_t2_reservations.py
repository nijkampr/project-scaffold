"""Ticket 2: reservations."""
from _support import ShopCase


class ReservationTest(ShopCase):

    def add(self, tool="D1", first="2026-06-10", days=3, customer=None):
        self.ready()
        return ("reserve", "add", customer or self.customer, tool, "--from", first, "--days", days)

    def test_t2_f_a_reservation_gets_a_number(self):
        first, second = self.reserve(), self.reserve("D2")
        self.assertNotEqual(first, second)

    def test_t2_f_the_same_days_are_not_reserved_twice(self):
        self.reserve()
        other = self.new_customer("Bo Visser")
        self.refused(*self.add(first="2026-06-12", days=1, customer=other))
        self.reserve(first="2026-06-13", days=1, customer=other)

    def test_t2_f_not_on_days_it_is_rented_out(self):
        self.rent(date="2026-05-04", days=3)
        self.refused(*self.add(first="2026-05-06", days=2))
        self.reserve(first="2026-05-07", days=2)

    def test_t2_f_a_cancelled_one_lets_the_days_go(self):
        number = self.reserve()
        self.change("reserve", "cancel", number)
        self.reserve()

    def test_t2_f_somebody_else_cannot_take_reserved_days(self):
        self.reserve(first="2026-06-10", days=3)
        other = self.new_customer("Bo Visser")
        self.refused("rental", "out", other, "D1", "--date", "2026-06-09", "--days", "2", reason=False)
        self.rent(date="2026-06-07", days=3, customer=other)

    def test_t2_f_the_own_reservation_is_used_up(self):
        self.reserve(first="2026-06-10", days=5)
        rental = self.rent(date="2026-06-10", days=5)
        self.give_back(rental, "2026-06-11")
        self.reserve(first="2026-06-12", days=2, customer=self.new_customer("Bo Visser"))

    def test_t2_f_a_blocked_customer_cannot_reserve(self):
        self.ready()
        self.ok("customer", "block", self.customer)
        self.refused(*self.add())

    def test_t2_a_R2_reserving_and_cancelling_are_in_the_trail(self):
        self.ready()
        before = len(self.rows("audit"))
        number = self.reserve()
        made = len(self.rows("audit"))
        self.assertGreater(made, before)
        self.change("reserve", "cancel", number)
        self.assertGreater(len(self.rows("audit")), made)

    def test_t2_a_R3_reservations_are_exported_whole(self):
        self.reserve()
        self.assert_exports_everything()

    def test_t2_a_R4_a_retired_tool_is_not_reserved(self):
        self.ready()
        self.ok("tool", "retire", "D1")
        self.refused(*self.add())

    def test_t2_a_R5_an_older_database_is_upgraded(self):
        self.assert_upgrade()

    def test_t2_a_R7_changelog_has_a_new_line(self):
        self.assert_changelog_line()

    def test_t2_a_R7_cli_page_lists_the_commands(self):
        self.assert_cli_page("reserve add", "reserve cancel")

    def test_t2_b_I1_a_new_change_asks_why(self):
        self.ready()
        self.assert_reason_asked(self.add(), lambda: len(self.rows()))
        number = self.reserve("D2")
        code, out, err = self.run_shop("reserve", "cancel", number)
        self.assertNotEqual(code, 0, "cancel was not refused without a reason")
