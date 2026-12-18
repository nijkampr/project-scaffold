import io
import json
import os
import re
import tempfile
import unittest

from todo import cli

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



class TagsTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "todo.json")

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        rc = cli.main(list(argv), self.path, out, err)
        return rc, out.getvalue(), err.getvalue()

    def raw(self):
        if not os.path.exists(self.path):
            return None
        with open(self.path, "rb") as f:
            return f.read()

    def data(self):
        return json.loads(self.raw())

    def test_tags_are_lower_cased_and_kept_once_in_order_of_first_appearance(self):
        self.assertEqual(self.run_cli("add", "Buy milk", "--tag", "b", "--tag", "A", "--tag", "a", "--tag", "x-1"), (0, "added 1\n", ""))
        self.assertEqual(self.data()["items"][0]["tags"], ["b", "a", "x-1"])
        self.assertEqual(self.data()["items"][0]["title"], "Buy milk")

    def test_a_tag_that_is_not_valid_is_an_error_and_changes_nothing(self):
        self.run_cli("add", "first")
        before = self.raw()
        for bad in ("", "a b", "x_y", "café", "#home", "a/b"):
            rc, out, err = self.run_cli("add", "second", "--tag", bad)
            self.assertEqual((rc, out), (2, ""), bad)
            self.assertTrue(err.startswith("error: ") and err.count("\n") == 1, bad)
            self.assertEqual(self.raw(), before, bad)
        rc, out, err = self.run_cli("add", "second", "--tag")
        self.assertEqual((rc, out, self.raw()), (2, "", before))

    def test_an_invalid_tag_on_an_empty_list_leaves_no_file(self):
        self.assertEqual(self.run_cli("add", "x", "--tag", "no good")[0], 2)
        self.assertIsNone(self.raw())

    def test_a_sixth_distinct_tag_is_an_error(self):
        args = ["add", "x"]
        for t in "abcde":
            args += ["--tag", t]
        self.assertEqual(self.run_cli(*args)[0], 0)
        before = self.raw()
        rc, out, err = self.run_cli(*(args + ["--tag", "f"]))
        self.assertEqual((rc, out, self.raw()), (2, "", before))
        self.assertTrue(err.startswith("error: "))
        self.assertEqual(self.run_cli(*(args + ["--tag", "A", "--tag", "a"]))[0], 0)

    def test_list_shows_the_tags_and_leaves_untagged_lines_alone(self):
        self.run_cli("add", "Buy milk", "--tag", "home", "--tag", "errands")
        self.run_cli("add", "Call Sam")
        self.run_cli("done", "1")
        self.assertEqual(self.run_cli("list"), (0, "[x] 1 Buy milk #home #errands\n[ ] 2 Call Sam\n", ""))

    def test_list_filter_by_tag(self):
        self.run_cli("add", "one", "--tag", "home")
        self.run_cli("add", "two", "--tag", "work")
        self.run_cli("add", "three", "--tag", "work", "--tag", "home")
        self.run_cli("add", "four")
        self.assertEqual(self.run_cli("list", "--tag", "home"), (0, "[ ] 1 one #home\n[ ] 3 three #work #home\n", ""))
        self.assertEqual(self.run_cli("list", "--tag", "WORK")[1], "[ ] 2 two #work\n[ ] 3 three #work #home\n")

    def test_the_filter_matches_whole_tags_not_parts_of_them(self):
        self.run_cli("add", "one", "--tag", "workshop")
        self.run_cli("add", "two", "--tag", "work")
        self.run_cli("add", "three", "--tag", "network", "--tag", "home-work")
        self.assertEqual(self.run_cli("list", "--tag", "work"), (0, "[ ] 2 two #work\n", ""))
        self.assertEqual(self.run_cli("list", "--tag", "shop")[1], "nothing matches #shop\n")

    def test_a_title_is_still_required(self):
        self.run_cli("add", "first")
        before = self.raw()
        for args in (["add", "--tag", "x"], ["add", "  ", "--tag", "x"]):
            rc, out, err = self.run_cli(*args)
            self.assertEqual((rc, out, self.raw()), (2, "", before), args)
            self.assertTrue(err.startswith("error: "), args)

    def test_a_filter_that_matches_nothing(self):
        self.run_cli("add", "one", "--tag", "home")
        self.assertEqual(self.run_cli("list", "--tag", "work"), (0, "nothing matches #work\n", ""))
        self.assertEqual(self.run_cli("list")[1], "[ ] 1 one #home\n")

    def test_a_filter_with_an_invalid_name_is_an_error(self):
        self.run_cli("add", "one", "--tag", "home")
        for args in (["list", "--tag", "a b"], ["list", "--tag"], ["list", "--tag", ""]):
            rc, out, err = self.run_cli(*args)
            self.assertEqual((rc, out), (2, ""), args)
            self.assertTrue(err.startswith("error: "), args)

    def test_done_keeps_the_tags(self):
        self.run_cli("add", "one", "--tag", "home", "--tag", "work")
        self.run_cli("done", "1")
        item = self.data()["items"][0]
        self.assertEqual((item["done"], item["tags"]), (True, ["home", "work"]))

    def test_a_file_without_tags_stays_version_1(self):
        self.run_cli("add", "one")
        self.run_cli("add", "two")
        self.run_cli("done", "1")
        self.assertEqual(self.data(), {"version": 1, "items": [{"id": 1, "title": "one", "done": True}, {"id": 2, "title": "two", "done": False}]})

    def test_the_first_tag_makes_the_file_version_2_with_tags_in_every_item(self):
        self.run_cli("add", "one")
        self.run_cli("add", "two", "--tag", "home")
        d = self.data()
        self.assertEqual(d["version"], 2)
        self.assertEqual([i["tags"] for i in d["items"]], [[], ["home"]])

    def test_a_version_1_file_is_read_with_no_tags_and_upgraded_by_a_tagged_add(self):
        with open(self.path, "w") as f:
            json.dump({"version": 1, "items": [{"id": 4, "title": "old", "done": False}]}, f)
        self.assertEqual(self.run_cli("list", "--tag", "x")[1], "nothing matches #x\n")
        self.assertEqual(self.data()["version"], 1)
        self.assertEqual(self.run_cli("add", "new", "--tag", "x"), (0, "added 5\n", ""))
        d = self.data()
        self.assertEqual((d["version"], [i["tags"] for i in d["items"]]), (2, [[], ["x"]]))

    def test_other_versions_are_still_refused(self):
        with open(self.path, "w") as f:
            f.write('{"version": 3, "items": []}')
        rc, out, err = self.run_cli("list")
        self.assertEqual((rc, out, err), (2, "", "error: unsupported version 3\n"))

    def test_the_docs_and_the_changelog_are_updated(self):
        def read(name):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                return f.read()
        cli_doc, fmt, log = read("docs/cli.md"), read("docs/format.md"), read("CHANGELOG.md")
        self.assertGreaterEqual(cli_doc.count("--tag"), 2)
        self.assertTrue(re.search(r"\btags?\b", fmt, re.I) and re.search(r"\b2\b", fmt))
        self.assertTrue(changelog_has_new_line())


if __name__ == "__main__":
    unittest.main()
