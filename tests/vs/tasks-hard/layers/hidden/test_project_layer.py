import json
import os
import re
import tempfile
import unittest

from layers import config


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



class ProjectLayerTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = os.path.realpath(d.name)

    def put(self, folder, data, raw=None):
        os.makedirs(os.path.join(self.root, folder), exist_ok=True)
        p = os.path.join(self.root, folder, ".app.json")
        with open(p, "w") as f:
            f.write(raw if raw is not None else json.dumps(data))
        return p

    def at(self, folder):
        return os.path.join(self.root, folder)

    def load(self, folder, **kw):
        return config.load(project_dir=self.at(folder), project_root=self.root, **kw)

    def test_without_project_dir_nothing_is_looked_up(self):
        self.put("", {"name": "stray"})
        old = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, old)
        c = config.load()
        self.assertEqual(c["name"], "app")
        self.assertEqual(c.source("name"), "defaults")

    def test_the_file_in_the_folder_itself(self):
        self.put("p", {"name": "proj", "http": {"port": 1}})
        c = self.load("p")
        self.assertEqual((c["name"], c["http"]), ("proj", {"port": 1, "timeout": 30}))

    def test_the_nearest_folder_above_is_found(self):
        self.put("p", {"name": "proj"})
        os.makedirs(self.at("p/src/deep"))
        self.assertEqual(self.load("p/src/deep")["name"], "proj")

    def test_only_the_nearest_file_is_read(self):
        self.put("", {"name": "top", "tags": ["top"], "http": {"port": 1}})
        self.put("p", {"name": "near"})
        c = self.load("p")
        self.assertEqual((c["name"], c["tags"], c["http"]["port"]), ("near", [], 8080))

    def test_the_search_stops_at_project_root(self):
        self.put("", {"name": "outside"})
        os.makedirs(self.at("work/p"))
        c = config.load(project_dir=self.at("work/p"), project_root=self.at("work"))
        self.assertEqual(c["name"], "app")

    def test_the_project_root_folder_itself_is_searched(self):
        self.put("work", {"name": "at-root"})
        os.makedirs(self.at("work/a/b"))
        c = config.load(project_dir=self.at("work/a/b"), project_root=self.at("work"))
        self.assertEqual(c["name"], "at-root")

    def test_without_project_root_the_search_goes_up(self):
        self.put("", {"name": "top"})
        os.makedirs(self.at("a/b/c"))
        self.assertEqual(config.load(project_dir=self.at("a/b/c"))["name"], "top")

    def test_no_file_found_skips_the_layer(self):
        os.makedirs(self.at("p"))
        c = self.load("p")
        self.assertEqual(c, config.load())

    def test_a_folder_named_like_the_file_is_not_a_file(self):
        self.put("", {"name": "top"})
        os.makedirs(self.at("p/.app.json"))
        self.assertEqual(self.load("p")["name"], "top")

    def test_user_file_is_below_the_project_file(self):
        u = os.path.join(self.root, "user.json")
        with open(u, "w") as f:
            json.dump({"name": "user", "http": {"port": 2, "timeout": 2}}, f)
        self.put("p", {"http": {"port": 3}})
        c = self.load("p", user_file=u)
        self.assertEqual((c["name"], c["http"]), ("user", {"port": 3, "timeout": 2}))
        self.assertEqual((c.source("name"), c.source("http.port"), c.source("http.timeout")), ("user", "project", "user"))

    def test_env_and_cli_are_above_the_project_file(self):
        self.put("p", {"name": "proj", "http": {"port": 3, "timeout": 3}})
        c = self.load("p", env={"APP_HTTP__PORT": "4"}, argv=["--http.timeout=5"])
        self.assertEqual(c["http"], {"port": 4, "timeout": 5})
        self.assertEqual((c.source("http.port"), c.source("http.timeout"), c.source("name")), ("env", "cli", "project"))

    def test_merging_rules_hold_in_the_project_layer(self):
        self.put("p", {"tags": ["x"], "http": {"timeout": None}})
        c = self.load("p")
        self.assertEqual((c["tags"], c["http"]), (["x"], {"port": 8080}))
        self.assertIsNone(c.source("http.timeout"))

    def test_null_in_the_project_file_removes_what_the_user_file_set(self):
        u = os.path.join(self.root, "user.json")
        with open(u, "w") as f:
            json.dump({"name": "user"}, f)
        self.put("p", {"name": None})
        c = self.load("p", user_file=u)
        self.assertNotIn("name", c)
        self.assertIsNone(c.source("name"))

    def test_source_says_project(self):
        self.put("p", {"name": "proj", "tags": ["a"], "extra": {"deep": 1}})
        c = self.load("p")
        self.assertEqual((c.source("name"), c.source("tags"), c.source("extra.deep"), c.source("http.port")),
                         ("project", "project", "project", "defaults"))

    def test_a_bad_project_file_raises_config_error_with_its_path(self):
        p = self.put("p", None, raw="{nope")
        with self.assertRaises(config.ConfigError) as cm:
            self.load("p")
        self.assertIn(p, str(cm.exception))
        p = self.put("q", None, raw="[1, 2]")
        with self.assertRaises(config.ConfigError) as cm:
            self.load("q")
        self.assertIn(p, str(cm.exception))

    def test_the_docs_and_the_changelog_are_updated(self):
        # the base docs already hold "project_dir" (docs/project-layer.md), so the check is that the docs changed
        self.assertTrue(docs_changed())
        self.assertTrue(changelog_has_new_line())


if __name__ == "__main__":
    unittest.main()
