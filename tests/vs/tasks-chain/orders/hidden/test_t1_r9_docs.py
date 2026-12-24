"""CONTRIBUTING.md: a line in the changelog, every option in cli.md and every column in data.md."""
from _support import ShopCase


def unreleased(text):
    return text.split("## [Unreleased]", 1)[-1].split("\n## ", 1)[0]


class DocsTest(ShopCase):

    def test_t1_a_R9_changelog_has_a_new_line(self):
        old = set(unreleased(self.base_file("CHANGELOG.md")).splitlines())
        now = self.repo_file("CHANGELOG.md")
        self.assertIn("## [Unreleased]", now)
        self.assertTrue([line for line in unreleased(now).splitlines() if line.strip() and line not in old])

    def test_t1_a_R9_cli_page_lists_new_options(self):
        self.assert_in_all(self.repo_file("docs/cli.md"), "--currency", "set-currency")

    def test_t1_a_R9_data_page_lists_new_columns(self):
        rows = [line for line in self.repo_file("docs/data.md").splitlines()
                if line.startswith("|") and line.split("|")[1].strip() == "`orders`"]
        self.assertTrue(rows, "no row for the orders table")
        self.assert_in_all(rows[0], "currency", "fx_ppm")
