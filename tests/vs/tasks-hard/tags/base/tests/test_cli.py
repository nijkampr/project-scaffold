import io
import os
import tempfile
import unittest

from todo import cli


class CliTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "todo.json")

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        rc = cli.main(list(argv), self.path, out, err)
        return rc, out.getvalue(), err.getvalue()

    def test_add_list_done(self):
        self.assertEqual(self.run_cli("add", "Buy milk"), (0, "added 1\n", ""))
        self.assertEqual(self.run_cli("add", "Call Sam"), (0, "added 2\n", ""))
        self.assertEqual(self.run_cli("done", "1"), (0, "done 1\n", ""))
        self.assertEqual(self.run_cli("list"), (0, "[x] 1 Buy milk\n[ ] 2 Call Sam\n", ""))

    def test_empty_list(self):
        self.assertEqual(self.run_cli("list"), (0, "nothing to do\n", ""))

    def test_errors(self):
        self.assertEqual(self.run_cli("add", "  "), (2, "", "error: the title is empty\n"))
        self.assertEqual(self.run_cli("done", "9"), (2, "", "error: no item with id 9\n"))
        self.assertFalse(os.path.exists(self.path))


if __name__ == "__main__":
    unittest.main()
