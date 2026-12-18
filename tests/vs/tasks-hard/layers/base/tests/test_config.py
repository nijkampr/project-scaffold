import json
import os
import tempfile
import unittest

from layers import config


class ConfigTest(unittest.TestCase):
    def test_defaults(self):
        c = config.load()
        self.assertEqual(c["http"], {"port": 8080, "timeout": 30})
        self.assertEqual(c.source("http.port"), "defaults")

    def test_env_and_cli_win(self):
        c = config.load(env={"APP_HTTP__PORT": "9090"}, argv=["--http.timeout=5", "--name=shop"])
        self.assertEqual((c["http"], c["name"]), ({"port": 9090, "timeout": 5}, "shop"))
        self.assertEqual((c.source("http.port"), c.source("http.timeout")), ("env", "cli"))

    def test_user_file_and_null(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "u.json")
            with open(p, "w") as f:
                json.dump({"name": "mine", "tags": ["a"], "http": {"timeout": None}}, f)
            c = config.load(user_file=p)
            self.assertEqual((c["name"], c["tags"], c["http"]), ("mine", ["a"], {"port": 8080}))
            self.assertEqual(c.source("name"), "user")

    def test_bad_file(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "u.json")
            with open(p, "w") as f:
                f.write("{nope")
            with self.assertRaises(config.ConfigError) as cm:
                config.load(user_file=p)
            self.assertIn(p, str(cm.exception))
        self.assertEqual(config.load(user_file="/nonexistent/x.json")["name"], "app")


if __name__ == "__main__":
    unittest.main()
