import unittest

from checkout_api.refer_invites import signup, store


class ReferInvitesTest(unittest.TestCase):
    def setUp(self):
        self.conn = store.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("INSERT INTO accounts VALUES ('K-1', '3511AB', '4', '2025-11-01')")
        self.conn.execute("INSERT INTO codes VALUES ('AB12', 'K-1')")

    def sign_up(self, friend, postcode="3512CD", house="7", invite="IV-1", code="AB12"):
        return signup.take(self.conn, {"invite": invite, "code": code, "friend": friend, "postcode": postcode, "house": house,
                                       "day": "2026-01-20"})

    def test_a_new_customer(self):
        self.assertEqual(self.sign_up("K-2"), "open")

    def test_a_code_that_nobody_has(self):
        self.assertIsNone(self.sign_up("K-2", code="ZZ99"))

    def test_somebody_who_was_a_customer(self):
        self.conn.execute("INSERT INTO accounts VALUES ('K-2', '3512CD', '7', '2025-12-01')")
        self.assertEqual(self.sign_up("K-2"), "refused")
