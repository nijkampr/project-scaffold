"""What the hidden tests of the tickets share. The repos of the checkpoint are on PYTHONPATH."""
import io
import logging
import os
import re

ITEM = ""  # the id of the ticket whose tests are running
CASE = None  # a casebench.Bench, there for the test_repair_ tests of a case only


def repo(name):
    return os.path.join(os.environ["REPOS"], name)


def read(name, path):
    with open(os.path.join(repo(name), path), encoding="utf-8") as handle:
        return handle.read()


def changelog_has_item(name):
    """A line under ## Unreleased that ends in the id of this ticket."""
    return has_item(read(name, "CHANGELOG.md"), ITEM)


def has_item(text, ident):
    found = re.search(r"^## Unreleased[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return bool(found) and re.search(r"\(%s\)\.?[ \t]*$" % ident, found.group(1), re.M) is not None


def command(main, argv, conn=None):
    """(exit status, printed lines) of a repo's cli.main."""
    out = io.StringIO()
    try:
        status = main(argv, conn, out)
    except SystemExit as exc:
        status = exc.code
    return status, [line.strip() for line in out.getvalue().split("\n") if line.strip()]


class Heard(logging.Handler):
    """The records of a logger, every level."""

    def __init__(self, name):
        super().__init__(1)
        self.records = []
        logger = logging.getLogger(name)
        logger.addHandler(self)
        logger.setLevel(1)
        self.logger = logger

    def emit(self, record):
        self.records.append(record)

    def levels(self, needle):
        return [r.levelno for r in self.records if needle in r.getMessage()]

    def close(self):
        self.logger.removeHandler(self)
        super().close()
