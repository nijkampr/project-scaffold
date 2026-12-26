"""What the hidden tests of the tickets share. The repos of the checkpoint are on PYTHONPATH."""
import atexit
import io
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "clock"))

import pinned_clock  # noqa: E402

# with helpers.clock("2026-08-07T02:00:00", "UTC"): the moment and zone a test of hours or days is about
clock = pinned_clock.at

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


def put_setting(path, key, value):
    """Sets a value ("cents.big") in a config file, the way a setting of the host wins over the file of the repo."""
    with open(path, encoding="utf-8") as handle:
        try:
            config = json.load(handle)
        except ValueError:
            return
    place, names = config, key.split(".")
    for name in names[:-1]:
        place = place.setdefault(name, {}) if isinstance(place, dict) else None
    if isinstance(place, dict):
        place[names[-1]] = value
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(config, handle, indent=2)


_PLAY = """import json, runpy, sqlite3, sys
path, steps = json.load(sys.stdin)
for step in steps:
    if not step or isinstance(step[0], list):
        conn = sqlite3.connect(path)
        for sql, values in step:
            conn.execute(sql, values)
        conn.commit()
        conn.close()
        continue
    sys.argv = [step[0]] + step[1:]
    try:
        runpy.run_module(step[0], run_name="__main__", alter_sys=True)
    except SystemExit as exc:
        if exc.code:
            raise
"""
_copies = {}


def play(name, path, steps, settings=None):
    """Plays some days on the store at path. A step is a list of (SQL, values), for what comes in, or the words of a command
    behind "python3 -m". A command is run as the night runs it: from the root of the repo with that name, with the settings
    of the host {"<module>:<key>": value} in its config. So a test does not have to know which function a job calls, or with
    what. The repo itself is not touched. Raises AssertionError when a command ends in an error."""
    key = (repo(name), json.dumps(settings or {}, sort_keys=True))
    if key not in _copies:
        top = tempfile.mkdtemp(prefix="case-play.")
        atexit.register(shutil.rmtree, top, ignore_errors=True)
        _copies[key] = os.path.join(top, name)
        shutil.copytree(repo(name), _copies[key], symlinks=True, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        for where, value in (settings or {}).items():
            module, _, inside = where.partition(":")
            config = os.path.join(_copies[key], "config", module + ".json")
            if os.path.exists(config):
                put_setting(config, inside, value)
    # the clock folder stays first: a sitecustomize.py of the repo would take its place
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([pinned_clock.FOLDER, _copies[key], os.environ.get("PYTHONPATH", "")]))
    done = subprocess.run([sys.executable, "-c", _PLAY], input=json.dumps([path, steps]), cwd=_copies[key], env=env, text=True,
                          capture_output=True, timeout=60)
    if done.returncode == pinned_clock.FAILED:
        pinned_clock.broke("in a played job: " + done.stderr.strip()[-600:])
    if done.returncode:
        raise AssertionError("a job ended in an error: " + done.stderr.strip()[-600:])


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
