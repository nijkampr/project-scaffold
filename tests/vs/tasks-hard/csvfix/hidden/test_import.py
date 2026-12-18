import os
import re
import tempfile
import unittest

from tally import loader

HEAD = "date,category,amount\n"
ROOT = os.environ.get("VS_REPO", os.getcwd())

BASE = os.environ.get("VS_BASE", "")


def docs_of(root):
    out = {}
    for d, _, files in os.walk(os.path.join(root, "docs")):
        for f in files:
            with open(os.path.join(d, f), encoding="utf-8") as h:
                out[os.path.relpath(os.path.join(d, f), root)] = h.read()
    return out


def docs_mention_anew(name):
    """The name appears in a docs file that did not have it in the base."""
    old = docs_of(BASE)
    return any(name in t and name not in old.get(f, "") for f, t in docs_of(ROOT).items())


def docs_changed():
    """Some file under docs/ differs from the base (for a name the base docs already hold)."""
    return docs_of(ROOT) != docs_of(BASE)


def unreleased_of(root):
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
        return f.read().split("## [Unreleased]", 1)[1].split("\n## ", 1)[0]


def changelog_has_new_line():
    old = set(unreleased_of(BASE).splitlines())
    return any(l.strip() and l not in old for l in unreleased_of(ROOT).splitlines())



class ImportTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name

    def write(self, data, name="e.csv"):
        p = os.path.join(self.dir, name)
        with open(p, "wb") as f:
            f.write(data if isinstance(data, bytes) else data.encode("utf-8"))
        return p

    def fails(self, data):
        with self.assertRaises(loader.ImportFailed) as cm:
            loader.load(self.write(data))
        return str(cm.exception)

    def test_byte_order_mark_is_ignored(self):
        p = self.write(b"\xef\xbb\xbf" + (HEAD + "2026-03-01,food,1.5\n").encode())
        self.assertEqual(loader.load(p), [("2026-03-01", "food", 150)])

    def test_the_header_must_be_exact(self):
        for head in ("Date,category,amount\n", "date,category\n", "date,category,amount,note\n", "category,date,amount\n"):
            self.assertTrue(self.fails(head + "2026-03-01,food,1\n").startswith("line 1:"), head)

    def test_empty_file_is_a_wrong_header(self):
        self.assertTrue(self.fails(b"").startswith("line 1:"))
        self.assertTrue(self.fails(b"\xef\xbb\xbf").startswith("line 1:"))

    def test_file_problems_are_import_failed(self):
        with self.assertRaises(loader.ImportFailed):
            loader.load(os.path.join(self.dir, "missing.csv"))
        with self.assertRaises(loader.ImportFailed):
            loader.load(self.dir)
        with self.assertRaises(loader.ImportFailed):
            loader.load(self.write(HEAD.encode() + b"2026-03-01,caf\xe9,3\n"))

    def test_the_message_names_the_first_bad_line(self):
        msg = self.fails(HEAD + "2026-03-01,food,1\n2026-03-02,fuel\n2026-13-45,x,y\n")
        self.assertTrue(msg.startswith("line 3:"), msg)

    def test_blank_lines_are_skipped_but_counted(self):
        p = self.write(HEAD + "\n2026-03-01,food,1\n\n\n2026-03-02,fuel,2\n")
        self.assertEqual([e.cents for e in loader.load(p)], [100, 200])
        self.assertTrue(self.fails(HEAD + "\n2026-03-01,food,1\n\n\n2026-03-02,fuel,x\n").startswith("line 6:"))

    def test_wrong_number_of_fields(self):
        self.assertTrue(self.fails(HEAD + "2026-03-01,food\n").startswith("line 2:"))
        self.assertTrue(self.fails(HEAD + "2026-03-01,food,1,extra\n").startswith("line 2:"))

    def test_the_date_must_be_a_real_day_in_iso_form(self):
        for bad in ("2026-02-30", "26-03-01", "2026-3-1", "20260301", "2026/03/01", "tomorrow"):
            self.assertTrue(self.fails(HEAD + bad + ",food,1\n").startswith("line 2:"), bad)

    def test_an_empty_category_is_a_bad_line(self):
        self.assertTrue(self.fails(HEAD + "2026-03-01,   ,1\n").startswith("line 2:"))

    def test_a_refused_amount_is_a_bad_line_with_its_number(self):
        for bad in ("", "-3", "abc", "1,234.5", "$4"):
            self.assertTrue(self.fails(HEAD + "2026-03-01,food,1\n2026-03-02,fuel,%s\n" % bad).startswith("line 3:"), bad)

    def test_quotes_and_windows_line_endings(self):
        p = self.write('date,category,amount\r\n2026-03-01,"food, drink","1,5"\r\n2026-03-02,"the ""big"" one",2\r\n')
        self.assertEqual(loader.load(p), [("2026-03-01", "food, drink", 150), ("2026-03-02", 'the "big" one', 200)])

    def test_spaces_are_stripped_and_amounts_go_through_parse_cents(self):
        p = self.write(HEAD + " 2026-03-01 , food , 0.125 \n2026-03-02,fuel,12,5\n".replace("12,5", '"12,5"'))
        self.assertEqual(loader.load(p), [("2026-03-01", "food", 13), ("2026-03-02", "fuel", 1250)])

    def test_file_order_is_kept(self):
        p = self.write(HEAD + "2026-03-05,b,1\n2026-03-01,a,2\n")
        self.assertEqual([e.category for e in loader.load(p)], ["b", "a"])

    def test_a_good_file_with_a_bom_and_blank_first_data_line(self):
        p = self.write(b"\xef\xbb\xbf" + (HEAD + "\n2026-03-01,food,1\n").encode())
        self.assertEqual(len(loader.load(p)), 1)

    def test_the_docs_and_the_changelog_are_updated(self):
        # the task names no new identifier, so the check is that the docs changed
        self.assertTrue(docs_changed())
        self.assertTrue(changelog_has_new_line())


if __name__ == "__main__":
    unittest.main()
