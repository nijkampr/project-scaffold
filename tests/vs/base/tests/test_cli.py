import contextlib
import io
import unittest

from parcel import cli


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = cli.main(argv)
        return rc, out.getvalue(), err.getvalue()

    def test_quote(self):
        self.assertEqual(self.run_cli(["quote", "1500", "3"]), (0, "9.60\n", ""))
        self.assertEqual(self.run_cli(["quote", "1500", "3", "--express"]), (0, "11.04\n", ""))

    def test_bad_zone(self):
        rc, out, err = self.run_cli(["quote", "100", "9"])
        self.assertEqual((rc, out), (2, ""))
        self.assertTrue(err.startswith("error: "))


if __name__ == "__main__":
    unittest.main()
