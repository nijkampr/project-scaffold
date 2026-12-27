import unittest

from ledger_service.standin_claims import claim, store


class StandinClaims(unittest.TestCase):
    def test_a_line_is_claimed_once(self):
        conn = store.connect(":memory:")
        conn.execute("INSERT INTO shortages VALUES ('SO1-1', 'SO1', 1, 'A-100', 'S-10', 2, 299, '2026-01-20')")
        claim.run(conn, "2026-01-20")
        claim.run(conn, "2026-01-21")
        self.assertEqual([r["cents"] for r in conn.execute("SELECT cents FROM claims")], [598])
