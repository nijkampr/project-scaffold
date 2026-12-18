import os
import tempfile
import unittest

from todo import store


class StoreTest(unittest.TestCase):
    def test_round_trip_and_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.json")
            self.assertEqual(store.load(p), [])
            store.save(p, [{"id": 1, "title": "a", "done": False}])
            self.assertEqual(store.load(p), [{"id": 1, "title": "a", "done": False}])
            with open(p, "w") as f:
                f.write('{"version": 7, "items": []}')
            with self.assertRaises(store.StoreError):
                store.load(p)


if __name__ == "__main__":
    unittest.main()
