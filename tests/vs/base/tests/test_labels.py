import unittest

from parcel import labels


class LabelsTest(unittest.TestCase):
    def test_standard_label(self):
        self.assertEqual(labels.label_text({"weight_g": 500, "zone": 1}), "ZONE 1 | 0.5 kg | STANDARD | 4.50")

    def test_express_label(self):
        self.assertEqual(labels.label_text({"weight_g": 1500, "zone": 2, "express": True}),
                         "ZONE 2 | 1.5 kg | EXPRESS | 8.74")


if __name__ == "__main__":
    unittest.main()
