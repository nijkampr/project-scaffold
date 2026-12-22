from _support import ShopCase

from shop import api


class CustomerRecordTests(ShopCase):

    def test_edit_and_show_contact_data(self):
        self.run_ok("customer", "edit", self.customer, "--contact", "Sam",
                    "--email", "sam@example.org", "--phone", "010-1234567",
                    "--limit", "500.00")
        text = self.run_ok("customer", "show", self.customer)
        self.assertIn("Contact: Sam", text)
        self.assertIn("Email: sam@example.org", text)
        self.assertIn("Phone: 010-1234567", text)
        self.assertIn("Credit limit: EUR 500.00", text)

    def test_a_bad_email_is_refused(self):
        code, _, err = self.run_shop("customer", "edit", self.customer, "--email", "sam")
        self.assertEqual(code, 2)
        self.assertIn("email", err)

    def test_edit_without_a_change_is_refused(self):
        self.assertEqual(self.run_shop("customer", "edit", self.customer)[0], 2)

    def test_a_blocked_customer_cannot_order(self):
        order = self.draft()
        self.run_ok("customer", "block", self.customer, "--reason", "moved away")
        for command in (("new", self.customer, "--date", "2026-03-04"),
                        ("confirm", order, "--date", "2026-03-04"),
                        ("copy", order, "--date", "2026-03-04")):
            code, _, err = self.run_shop("order", *command)
            self.assertEqual(code, 2)
            self.assertIn("blocked", err)
        self.assertIn("Blocked: moved away",
                      self.run_ok("customer", "show", self.customer))
        self.run_ok("customer", "unblock", self.customer)
        self.run_ok("order", "confirm", order, "--date", "2026-03-04")

    def test_list_can_show_only_the_blocked(self):
        other = self.run_ok("customer", "add", "Big Buyer").strip()
        self.run_ok("customer", "block", other, "--reason", "closed")
        everyone = self.run_ok("customer", "list")
        self.assertIn("Cafe Noord", everyone)
        self.assertIn("Big Buyer", everyone)
        blocked = self.run_ok("customer", "list", "--blocked")
        self.assertNotIn("Cafe Noord", blocked)
        self.assertIn("Big Buyer", blocked)

    def test_addresses_are_listed_with_the_default_first(self):
        self.run_ok("address", "add", self.customer, "Dock 3", "Havenstad")
        self.run_ok("address", "add", self.customer, "Quay 9", "Zeedorp")
        lines = self.run_ok("address", "list", self.customer).splitlines()
        self.assertIn("(default)", lines[0])
        self.assertIn("Dock 3", lines[0])
        self.assertNotIn("(default)", lines[1])

    def test_api_contact_data(self):
        conn = api.connect(self.db)
        self.addCleanup(conn.close)
        api.edit_customer(conn, int(self.customer), phone="010-1")
        self.assertEqual(api.customer(conn, int(self.customer))["phone"], "010-1")
