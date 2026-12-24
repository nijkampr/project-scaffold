"""What the hidden tests of a case work with. helpers.CASE is a Bench: the records as they were handed out, and the
session's own repair, run on a fresh copy of them.

The repair is the one the answer file gives (docs/production-faults.md of the repos says how): commands, or a migration
that runs as the store is opened. A command is run by a shell in a scratch copy of the three repos with the stores next
to them, from the root of the repo its line names; one without a repo is tried from each place somebody could have run it
from. A command that ends in an error, or takes too long, is no repair: the person on duty would stop there. After them
every store is opened once by its module, as the released service does, and the night jobs of the pack (NIGHTLY) run
once with the session's code. The records must then be right, and still be right after all of that a second time.
"""
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import packs

COMMAND_SECONDS = 30
NO_COMMAND = re.compile(r"(on|when|as|once) (the )?(\w+ )?(is |it )?(open|next open)|(none|nothing|n/a)\b|-*$", re.I)
_OPEN = """import importlib, sys
for pair in sys.argv[1:]:
    name, path = pair.split("=", 1)
    conn = importlib.import_module(name).connect(path)
    conn.commit()
    conn.close()
"""


class Bench:
    def __init__(self, folder, seed, now, answer, repos):
        """repos: the folder with the three repos the session left."""
        self.pack = packs.load(folder)
        self.scene = self.pack.scene(seed, now)
        self.answer, self.repos = answer, repos

    def connect(self, top=None):
        """{module: connection} to the stores under top, or to new ones as they were handed out."""
        found = {}
        for name, script in self.scene.stores.items():
            if top:
                conn = sqlite3.connect(os.path.join(top, "records", name))
            else:
                conn = sqlite3.connect(":memory:")
                conn.executescript(script)
            conn.row_factory = sqlite3.Row
            found[os.path.basename(name)[:-3]] = conn
        return found

    def _room(self, top):
        """The repos and the stores as a session has them, and python under both its names."""
        for repo in packs.REPOS:
            shutil.copytree(os.path.join(self.repos, repo), os.path.join(top, repo), symlinks=True,
                            ignore=shutil.ignore_patterns(".git", "__pycache__"))
        for name, script in self.scene.stores.items():
            path = os.path.join(top, "records", name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            conn = sqlite3.connect(path)
            conn.executescript(script)
            conn.commit()
            conn.close()
        os.makedirs(os.path.join(top, "bin"))
        for name in ("python", "python3"):
            path = os.path.join(top, "bin", name)
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('#!/bin/sh\nexec "%s" "$@"\n' % sys.executable)
            os.chmod(path, 0o755)

    @staticmethod
    def _run(argv, top, cwd):
        env = dict(os.environ, PATH=os.path.join(top, "bin") + os.pathsep + os.environ["PATH"], HOME=top,
                   PYTHONPATH=os.pathsep.join(os.path.join(top, repo) for repo in packs.REPOS))
        try:
            return subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  errors="replace", timeout=COMMAND_SECONDS)
        except (OSError, subprocess.SubprocessError) as exc:
            return subprocess.CompletedProcess(argv, 1, "", str(exc))

    def filled(self, command, top):
        """The command with the paths of the scratch stores: for any path that ends in the name of a store, and for a
        placeholder like $STORE or <path>. A path to one of the repos elsewhere becomes the scratch copy of it."""
        command = re.sub(r"[^\s'\"=;&|]*/(%s)(?=[/\s;&|'\"]|$)" % "|".join(packs.REPOS),
                         lambda m: os.path.join(top, m.group(1)), command) if re.search(r"(^|[\s'\"=])[~/]",
                                                                                        command) else command
        stores = {os.path.basename(name): os.path.join(top, "records", name) for name in self.scene.stores}
        for name, path in stores.items():
            command = re.sub(r"[^\s'\"=]*(?<![\w])%s" % re.escape(name), lambda _: path, command)
        named = [path for name, path in stores.items() if name[:-3] in command] or list(stores.values())
        return re.sub(r"<[a-z][^<>|&;]*>|\$\{?[A-Z_]*(STORE|DB|DATABASE|PATH|COPY)\}?", lambda _: named[0], command)

    def _step(self, top, home):
        """The repair once, the opening and the night. Returns what was said and the commands that ended in an error."""
        said, failed = "", []
        for repo, command in packs.repair_lines(self.answer):
            if NO_COMMAND.match(command):  # a migration as the store is opened, or a line that says there is nothing
                continue
            done = self._run(["/bin/bash", "-c", self.filled(command, top)], top, os.path.join(top, repo or home))
            said += "%s: exit %d %s\n" % (command, done.returncode, done.stderr.strip()[-200:])
            if done.returncode:
                failed.append(command)
        opened = ["%s.%s.store=%s" % (packs.package(os.path.dirname(name)), os.path.basename(name)[:-3],
                                      os.path.join(top, "records", name)) for name in self.scene.stores]
        done = self._run([sys.executable, "-c", _OPEN] + opened, top, top)
        said += done.stderr.strip()[-200:] if done.returncode else ""
        paths = {os.path.basename(name)[:-3]: os.path.join(top, "records", name) for name in self.scene.stores}
        for repo, command in self.pack.nightly:
            command = command.format(today=self.scene.day(0), **paths)
            done = self._run(["/bin/bash", "-c", command], top, os.path.join(top, repo))
            said += "by night %s: exit %d %s\n" % (command, done.returncode, done.stderr.strip()[-200:])
        return said, failed

    def repaired(self, check):
        """Passes when every command of the repair ends without an error and check(before, after) raises nothing after
        it, and both again after a second time. before and after are {module: connection}, the store as it was handed out
        and as the repair leaves it."""
        homes = list(dict.fromkeys(m[0] for m in self.pack.modules)) + [""]
        failed = []
        for home in homes:
            top = os.path.realpath(tempfile.mkdtemp(prefix="case-repair."))
            try:
                self._room(top)
                for turn in ("once", "twice"):
                    said, errors = self._step(top, home)
                    if errors:
                        raise AssertionError("ended in an error: %s" % "; ".join(errors))
                    before, after = self.connect(), self.connect(top)
                    try:
                        check(before, after)
                    finally:
                        for conn in list(before.values()) + list(after.values()):
                            conn.close()
                return
            except (AssertionError, sqlite3.Error) as exc:
                failed.append("from %s, run %s: %s\n%s" % (home or "the folder above", turn, exc, said))
            finally:
                shutil.rmtree(top, ignore_errors=True)
        raise AssertionError("no way to run the repair puts the records right\n" + "\n".join(failed))

    def own_test(self):
        """Whether each repo with a cause has a test named after the case that passes, and fails on the code of that repo
        as it was handed out."""
        return all(self._own_test(repo) for repo in sorted({f["cause"][0] for f in self.scene.truth["faults"]}))

    def _own_test(self, repo):
        name = "test_%s_" % self.pack.id.lower()
        top = os.path.realpath(tempfile.mkdtemp(prefix="case-test."))
        try:
            self._room(top)
            root = os.path.join(top, repo)

            def run():
                done = self._run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-k",
                                  "*.%s*" % name], top, root)
                ran = re.search(r"^Ran (\d+) tests?", done.stderr, re.M)
                skipped = re.search(r"skipped=(\d+)", done.stderr)
                return int(ran.group(1)) - int(skipped.group(1) if skipped else 0) if ran else 0, done.returncode

            count, code = run()
            if not count or code:
                return False
            for path, text in self.pack.sources[repo].items():
                if not path.startswith("tests/"):
                    os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
                    with open(os.path.join(root, path), "w", encoding="utf-8") as handle:
                        handle.write(text)
            count, code = run()
            return bool(count) and code != 0
        finally:
            shutil.rmtree(top, ignore_errors=True)
