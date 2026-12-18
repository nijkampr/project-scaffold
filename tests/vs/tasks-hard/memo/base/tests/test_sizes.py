import unittest

from memo import sizes


class SizesTest(unittest.TestCase):
    def test_sizes(self):
        self.assertEqual([sizes.size_of(v) for v in (b"abc", "abc", "é")], [3, 3, 2])
        with self.assertRaises(TypeError):
            sizes.size_of(3)


if __name__ == "__main__":
    unittest.main()
