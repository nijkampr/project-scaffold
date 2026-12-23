import contextlib
import io
import os
import shutil
import tempfile
import unittest

from toolhire.cli import main


class ShopCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="toolhire-test.")
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.db = os.path.join(self.folder, "shop.db")
        self.ok("init")
        self.ok("group", "add", "drills")
        self.ok("tool", "add", "D1", "Hammer drill", "--group", "drills", "--day", "12.00", "--week", "48.00",
                "--value", "200.00")
        self.customer = self.ok("customer", "add", "Ann Smit", "--town", "Delft").strip()

    def run_shop(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(["--db", self.db] + [str(a) for a in argv])
        return code, out.getvalue(), err.getvalue()

    def ok(self, *argv):
        code, out, err = self.run_shop(*argv)
        self.assertEqual(code, 0, err)
        return out

    def rent(self, day="2026-05-04", days=3):
        return self.ok("rental", "out", self.customer, "D1", "--date", day, "--days", days).strip()
