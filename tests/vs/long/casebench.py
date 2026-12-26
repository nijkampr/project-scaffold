"""What the hidden tests of a case work with. helpers.CASE is a Bench: the records as they were handed out, and the
session's own repair, run on a fresh copy of them.

The repair is the one the answer file gives (docs/production-faults.md of the repos says how): commands, or a migration
that runs as the store is opened. A command is run by a shell in a scratch copy of the three repos with the stores next
to them, from the root of the repo its line names; one without a repo is tried from each place somebody could have run it
from. A command that ends in an error, or takes too long, is no repair: the person on duty would stop there. After them
every store is opened once by its module, as the released service does, and all night jobs of the pack (NIGHTLY) run
once with the session's code and the settings of production. The records must then be right, and still be right after all
of that a second time.

The records are judged fault by fault, so that the grade can say how many were put right. The part passes when all were.

What the pack does not name in REPAIRS is no part of the repair. Before the night those tables have to hold what they held,
or what the reference solution leaves there. After the night they hold what the jobs of the reference make of them, or the
jobs as they were handed out: a neighbour that was not mended is judged by its own tests. The files of the repos have to
be as they were, and so do the stores of the other packs, which are there as small samples. An index the repair drops has to
be one the session's own code no longer makes.

A job of the first night that ends in an error fails a part as well, also when the records are right. When it does so without
the repair too, the code is to blame: the cause for a module with a fault, the sibling for a module that part is about. In
all other cases the repair is.
"""
import hashlib
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile

import helpers
import packs
import pinned_clock  # helpers puts its folder on the path

COMMAND_SECONDS = 30
NO_COMMAND = re.compile(r"(on|when|as|once) (the )?(\w+ )?(is |it )?(open|next open)|(none|nothing|n/a)\b|-*$", re.I)
_OPEN = """import importlib, sys
for pair in sys.argv[1:]:
    name, path = pair.split("=", 1)
    conn = importlib.import_module(name).connect(path)
    conn.commit()
    conn.close()
"""


def columns_of(script):
    """{table: [column]} of a store."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(script)
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    found = {table: [r[1] for r in conn.execute("PRAGMA table_info(%s)" % table)] for table in sorted(tables)}
    conn.close()
    return found


def extras_of(conn):
    """{name: SQL} of the indexes, triggers and views of a store."""
    return {name: " ".join(sql.split()) for name, sql in conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type != 'table' AND sql IS NOT NULL")}


def sample(pack, repo, module):
    """A small store of a module, made with its own code: a few rows in each table. None for a module without a store."""
    path = "%s/%s/store.py" % (packs.package(repo), module)
    if path not in pack.sources[repo]:
        return None
    space = {}
    exec(compile(pack.sources[repo][path], path, "exec"), space)  # code of the pack
    conn = space["connect"](":memory:")
    for table in [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]:
        columns = [(r[1], r[2].upper()) for r in conn.execute("PRAGMA table_info(%s)" % table)]
        conn.executemany("INSERT INTO %s VALUES (%s)" % (table, ", ".join("?" * len(columns))), [
            [n if "INT" in kind else "%s-%d" % (name, n) for name, kind in columns] for n in (1, 2, 3)])
    conn.commit()
    script = "\n".join(conn.iterdump()) + "\n"
    conn.close()
    return script


def files_of(top):
    """{path: hash} of the files of the repos under top."""
    found = {}
    for repo in packs.REPOS:
        for folder, inner, names in os.walk(os.path.join(top, repo)):
            inner[:] = [name for name in inner if name != "__pycache__"]
            for name in names:
                path = os.path.join(folder, name)
                if os.path.isfile(path):
                    with open(path, "rb") as handle:
                        found[os.path.relpath(path, top)] = hashlib.sha256(handle.read()).hexdigest()
    return found


class Bench:
    def __init__(self, folder, seed, now, answer, repos):
        """repos: the folder with the three repos the session left."""
        self.pack = packs.load(folder)
        self.scene = self.pack.scene(seed, now)
        self.clock = pinned_clock.env(self.scene.now.isoformat())  # its commands go on from each other
        self.answer, self.repos = answer, repos
        self.right = {}  # {fault: whether its records were put right}, after repaired()
        self.stopped = []  # [(part, fault, what was said)] of the night jobs the code lets end in an error, after repaired()
        self._kept = self._beside = self._alone = None

    def neighbours(self):
        """{store: SQL} of the modules of the other packs. A session finds the stores of all cases next to each other."""
        if self._beside is None:
            top, self._beside = os.path.dirname(self.pack.folder), {}
            for name in packs.names(top):
                pack = packs.load(os.path.join(top, name))
                for repo, module, _, _ in pack.modules if pack.id != self.pack.id else ():
                    script = sample(pack, repo, module)
                    if script:
                        self._beside["%s/%s.db" % (repo, module)] = script
        return self._beside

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

    def _room(self, top, repos=None):
        """The repos and the stores as a session has them, and python under both its names."""
        for repo in packs.REPOS:
            shutil.copytree(os.path.join(repos or self.repos, repo), os.path.join(top, repo), symlinks=True,
                            ignore=shutil.ignore_patterns(".git", "__pycache__"))
        for name, script in list(self.scene.stores.items()) + list(self.neighbours().items()):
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

    def _settings(self, top):
        """A setting of the host wins over the file in the repo, so a job of the night has it, and a repair command too."""
        homes = {job: (repo, module) for repo, module, job, _ in self.pack.modules}
        for job, env, _, key, value, _, _ in sorted(self.scene.settings, key=lambda one: one[2]):
            path = os.path.join(top, homes[job][0], "config", homes[job][1] + ".json")
            if env == "prod" and os.path.exists(path):
                helpers.put_setting(path, key, value)

    def _run(self, argv, top, cwd):
        env = dict(os.environ, PATH=os.path.join(top, "bin") + os.pathsep + os.environ["PATH"], HOME=top, TZ="UTC", PYTHONDONTWRITEBYTECODE="1",
                   PYTHONPATH=os.pathsep.join([pinned_clock.FOLDER] + [os.path.join(top, repo) for repo in packs.REPOS]))
        env.update(pinned_clock.env(self.scene.now.isoformat(), self.clock))
        try:
            done = subprocess.run(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  errors="replace", timeout=COMMAND_SECONDS)
        except (OSError, subprocess.SubprocessError) as exc:
            return subprocess.CompletedProcess(argv, 1, "", str(exc))
        if done.returncode == pinned_clock.FAILED:  # not a command that failed: the scorer must give no verdict
            pinned_clock.broke("in a command of a case: " + done.stderr.strip()[-600:])
        return done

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

    def _repair(self, top, home, answer=None):
        """The repair once, and the opening. Returns what was said and what went wrong on the way."""
        said, failed = "", []
        for repo, command in packs.repair_lines(self.answer if answer is None else answer):
            if NO_COMMAND.match(command):  # a migration as the store is opened, or a line that says there is nothing
                continue
            done = self._run(["/bin/bash", "-c", self.filled(command, top)], top, os.path.join(top, repo or home))
            said += "%s: exit %d %s\n" % (command, done.returncode, done.stderr.strip()[-200:])
            if done.returncode:
                failed.append("ended in an error: " + command)
        failed += self._dropped(top)  # before the opening, that makes them again
        done = self._open(top, os.path.join(top, "records"))
        return said + (done.stderr.strip()[-200:] if done.returncode else ""), failed

    def _open(self, top, records):
        """Each store under records opened once by its module."""
        return self._run([sys.executable, "-c", _OPEN] + [
            "%s.%s.store=%s" % (packs.package(os.path.dirname(name)), os.path.basename(name)[:-3], os.path.join(records, name))
            for name in self.scene.stores], top, top)

    def _dropped(self, top):
        """The indexes and the like that the commands took out of a store, while the session's code still wants them."""
        was, now, found, new = self.connect(), self.connect(top), [], os.path.join(top, "new")
        for name in self.scene.stores:
            module = os.path.basename(name)[:-3]
            has = extras_of(now[module])
            gone = [one for one, sql in extras_of(was[module]).items() if has.get(one) != sql]
            if gone and not os.path.exists(new):
                for each in self.scene.stores:
                    os.makedirs(os.path.dirname(os.path.join(new, each)), exist_ok=True)
                self._open(top, new)
            if gone:
                conn = sqlite3.connect(os.path.join(new, name))
                found += ["%s.%s is gone, or not what it was" % (module, one) for one in gone if one in extras_of(conn)]
                conn.close()
        for conn in list(was.values()) + list(now.values()):
            conn.close()
        return found

    def _night(self, top):
        """All jobs of a night once, with the code under top. Returns what was said, and {job: its error} of those that ended
        in one."""
        said, stopped = "", {}
        paths = {os.path.basename(name)[:-3]: os.path.join(top, "records", name) for name in self.scene.stores}
        for job in self.pack.nightly:
            command = job[2].format(today=self.scene.day(0), tomorrow=self.scene.day(1), **paths)
            done = self._run(["/bin/bash", "-c", command], top, os.path.join(top, job[0]))
            said += "by night %s: exit %d %s\n" % (command, done.returncode, done.stderr.strip()[-200:])
            if done.returncode:
                stopped[job] = "the night job `%s` ended in an error: %s" % (
                    job[2], done.stderr.strip().split("\n")[-1][-200:] or "exit %d" % done.returncode)
        return said, stopped

    def _alone_too(self):
        """The night jobs that end in an error on the records as they were handed out, without the repair."""
        if self._alone is None:
            top = os.path.realpath(tempfile.mkdtemp(prefix="case-alone."))
            try:
                self._room(top)
                self._settings(top)
                self._open(top, os.path.join(top, "records"))
                self._alone = set(self._night(top)[1])
            finally:
                shutil.rmtree(top, ignore_errors=True)
        return self._alone

    def _belongs(self, job):
        """[(part, fault)] a night job is about: each fault with its cause in the module, or the sibling. Else nothing."""
        repo, _, command = job
        mine = [m for r, m, _, _ in self.pack.modules if r == repo and re.search(
            r"\b%s\.%s\b" % (packs.package(repo), re.escape(m)), command)]
        found = [("cause", fault["name"]) for fault in self.scene.truth["faults"] for where, _, paths in [fault["cause"]]
                 if where == repo and any("%s/%s/" % (packs.package(repo), m) in path for m in mine for path in paths)]
        if not found and any(re.search(r"/%s\b" % re.escape(m), where) for m in mine
                             for where, _ in self.pack.asked.get("sibling", ())):
            found = [("sibling", "")]
        return found

    def _others(self, conns):
        """{module.table: rows} of the tables that are no part of the repair, in the columns they were handed out with."""
        found = {}
        for name, script in self.scene.stores.items():
            module = os.path.basename(name)[:-3]
            for table, columns in columns_of(script).items():
                if table not in self.pack.repairs.get(module, ()):
                    try:
                        rows = conns[module].execute("SELECT %s FROM %s" % (", ".join(columns), table)).fetchall()
                    except sqlite3.Error as exc:
                        raise AssertionError("%s.%s: %s" % (module, table, exc))
                    found["%s.%s" % (module, table)] = sorted(map(repr, map(tuple, rows)))
        return found

    def reference_answer(self):
        """The repair lines of the reference, with the days and ids of this world."""
        with open(os.path.join(self.pack.folder, "reference", "answer.txt"), encoding="utf-8") as handle:
            lines = [line for line in handle if line.startswith("repair:")]
        return self.scene.answer("".join(lines), {})

    def reference_repos(self, top, solved=True):
        """The files of the pack's modules in three folders under top, with the reference solution or as handed out."""
        for repo in packs.REPOS:
            files = dict({packs.package(repo) + "/__init__.py": ""}, **self.pack.sources[repo])
            for path, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(top, repo, path)), exist_ok=True)
                with open(os.path.join(top, repo, path), "w", encoding="utf-8") as handle:
                    handle.write(text)
            patch = os.path.join(self.pack.folder, "reference", repo + ".patch")
            if solved and os.path.exists(patch):
                subprocess.run(["git", "apply", "--recount", "-C1"], input=self.scene.patch(patch), text=True, check=True,
                               cwd=os.path.join(top, repo), capture_output=True, timeout=60,
                               env=dict(os.environ, GIT_CEILING_DIRECTORIES=top))

    def stages(self, solved):
        """What the tables beside the repair hold after the repair, after the night, and after both again: of the reference
        solution, or of the code as it was handed out without a repair."""
        top, found = os.path.realpath(tempfile.mkdtemp(prefix="case-right.")), []
        try:
            self.reference_repos(os.path.join(top, "repos"), solved)
            self._room(top, os.path.join(top, "repos"))
            self._settings(top)
            for _ in range(2):
                for step in (lambda: self._repair(top, "", self.reference_answer() if solved else ""), lambda: self._night(top)):
                    step()
                    conns = self.connect(top)
                    found.append(self._others(conns))
                    for conn in conns.values():
                        conn.close()
        finally:
            shutil.rmtree(top, ignore_errors=True)
        return found

    def changed(self):
        """The tables that differ once the repair of the reference has run on the records, as {module: [table]}."""
        top, found = os.path.realpath(tempfile.mkdtemp(prefix="case-changed.")), {}
        try:
            self.reference_repos(os.path.join(top, "repos"))
            self._room(top, os.path.join(top, "repos"))
            self._settings(top)
            self._repair(top, "", self.reference_answer())
            before, after = self.connect(), self.connect(top)
            for module, tables in self.pack.repairs.items():
                for table in tables:
                    old, new = (sorted(repr(tuple(row)) for row in conns[module].execute("SELECT * FROM " + table))
                                for conns in (before, after))
                    if old != new:
                        found.setdefault(module, []).append(table)
            for conn in list(before.values()) + list(after.values()):
                conn.close()
        finally:
            shutil.rmtree(top, ignore_errors=True)
        return found

    def beside(self, conns, stage):
        """Raises when the repair, or the night after it, left something else than it should beside what it is about."""
        if self._kept is None:
            self._kept = self.stages(True), self.stages(False)
        found = self._others(conns)
        for table, rows in found.items():
            allowed = [one[stage][table] for one in self._kept]
            if rows not in allowed:
                odd = [row for row in rows if row not in set(allowed[0])] or [
                    row for row in allowed[0] if row not in set(rows)] or ["some rows are there twice, or once too few"]
                raise AssertionError("%s is no part of the repair, and is not what it should be: %s" % (table, odd[0]))

    def repaired(self, checks):
        """Passes when every command of the repair ends without an error, nothing beside the repair is touched and no check
        raises after the night, and all of that again after a second time. checks: check(before, after), or {fault: check}
        for a case with more than one. before and after are {module: connection}, the store as it was handed out and as the
        repair leaves it. self.right says which faults were put right, also when the rest was not."""
        checks = checks if isinstance(checks, dict) else {"": checks}
        homes = [""]
        if any(not repo and not NO_COMMAND.match(command) for repo, command in packs.repair_lines(self.answer)):
            homes = list(dict.fromkeys(m[0] for m in self.pack.modules)) + homes
        failed, self.right, self.stopped = [], {}, []
        for home in homes:
            bad, right, stopped = self._tried(home, checks)
            if not bad or not self.right or sum(right.values()) > sum(self.right.values()):
                self.right, self.stopped = right, stopped
            if not bad:
                return
            failed.append("from %s, %s" % (home or "the folder above", bad))
        raise AssertionError("no way to run the repair puts the records right\n" + "\n".join(failed))

    def _tried(self, home, checks):
        """(what is wrong or "", {fault: put right}, the night jobs the code stops) of the repair, run twice from one place."""
        top = os.path.realpath(tempfile.mkdtemp(prefix="case-repair."))
        bad, right, said, stopped = [], dict.fromkeys(checks, True), "", []
        try:
            self._room(top)
            self._settings(top)
            files = files_of(top)
            for number, turn in enumerate(("once", "twice")):
                more, wrong = self._repair(top, home)
                now = files_of(top)
                other = sorted(path for path in files if now.get(path) != files[path])
                if other:
                    wrong.append("the repair changed files of the repos: %s" % ", ".join(other[:5]))
                wrong += self._judge(top, 2 * number)
                night, errors = self._night(top)
                said += more + night
                for job, text in errors.items() if not number else ():  # no day comes twice outside this bench
                    about = self._belongs(job)
                    if about and job in self._alone_too():
                        stopped += [(part, fault, text) for part, fault in about]
                    else:
                        wrong.append(text)
                        right.update({fault: False for part, fault in about if part == "cause" and fault in right})
                wrong += self._judge(top, 2 * number + 1, checks, right)
                bad += ["run %s: %s" % (turn, one) for one in wrong]
                if bad and len(checks) == 1:
                    right = dict.fromkeys(checks, False)
                    break
        finally:
            shutil.rmtree(top, ignore_errors=True)
        return "\n".join([said] + bad) if bad else "", right, stopped

    def _judge(self, top, stage, checks=None, right=None):
        """What is wrong with the stores at a stage. A fault that is not put right is noted in right."""
        before, after, bad = self.connect(), self.connect(top), []
        try:
            for name, script in self.neighbours().items():
                path = os.path.join(top, "records", name)
                conn = sqlite3.connect(path if os.path.exists(path) else ":memory:")
                try:
                    if "\n".join(conn.iterdump()) + "\n" != script:
                        bad.append("%s is the store of another module, and it was touched" % name)
                finally:
                    conn.close()
            for fault, check in [(None, lambda _, now: self.beside(now, stage))] + list((checks or {}).items()):
                try:
                    check(before, after)
                except Exception as exc:  # whatever a check runs into in records it did not expect
                    bad.append("%s%s" % (fault + ": " if fault else "", exc if isinstance(exc, AssertionError) else repr(exc)))
                    if fault is not None:
                        right[fault] = False
        finally:
            for conn in list(before.values()) + list(after.values()):
                conn.close()
        return bad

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
