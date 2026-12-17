import unittest

from parcel import report


class ReportTest(unittest.TestCase):
    def test_monthly_csv(self):
        orders = [
            {"id": 1, "date": "2026-03-01", "parcels": [{"weight_g": 500, "zone": 1}]},
            {"id": 2, "date": "2026-03-02", "parcels": [{"weight_g": 1500, "zone": 3}, {"weight_g": 500, "zone": 1}]},
        ]
        self.assertEqual(report.monthly_csv(orders),
                         "order,date,parcels,total\n1,2026-03-01,1,4.50\n2,2026-03-02,2,14.10\nTOTAL,,3,18.60\n")


if __name__ == "__main__":
    unittest.main()
