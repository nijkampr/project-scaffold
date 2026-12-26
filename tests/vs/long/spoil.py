"""Whether the hidden tests of a case still catch what they are there for, without a session.

hidden/spoils.py of a pack has small ways to be wrong, made on the reference solution:

    RECORDS = [(what is wrong, module, SQL for its store), ...]     # tried on the stores after the repair and the night
    CODE = [(what is wrong, "<repo>/<path>", old text, new text), ...]

The SQL may also be a function that gets {module: connection} and returns it, for what depends on another store.

Each has to fail a hidden test, and each assertion of hidden/test_item.py has to be the only one that stops at least one of
them: without that assertion it would pass. So an assertion that is taken out shows here, and so does one that nothing can
fail. One that is loosened shows when a spoil was off in the way it no longer looks at. An assertion that asks for something
nobody asked for does not show here: only a solution in right/ that does it another way finds that.

    python3 spoil.py OUT.json CASE.json         what the validator starts, with the reference's repos on PYTHONPATH
"""
import ast
import datetime as dt
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import casebench  # noqa: E402
import helpers  # noqa: E402
import packs  # noqa: E402
import pinned_clock  # noqa: E402

LIMIT = 900  # seconds for the tests on one spoiled copy, and on the reference with all its spoiled records


class Spoiled:
    """Stands in for the Bench: hands the check the stores it was given."""

    def __init__(self, bench, before, after):
        self.scene, self.before, self.after = bench.scene, before, after

    def repaired(self, checks):
        """Each check on its own, as in the Bench."""
        self.stops = []
        for check in checks.values() if isinstance(checks, dict) else [checks]:
            try:
                check(self.before, self.after)
            except Exception as exc:
                self.stops.append(exc)


def is_assert(node):
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr.startswith("assert")


def asserts(path):
    """[(first line, last line)] of the assertions in a test file."""
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read())
    return sorted((node.lineno, node.end_lineno) for node in ast.walk(tree) if is_assert(node))


def loaded(path, without=None):
    """The class of the hidden tests, without the assertion on one line if that is given."""
    class Out(ast.NodeTransformer):
        def visit_Expr(self, node):
            gone = is_assert(node.value) and node.lineno == without
            return ast.copy_location(ast.Pass(), node) if gone else self.generic_visit(node)

    with open(path, encoding="utf-8") as handle:
        tree = Out().visit(ast.parse(handle.read()))
    space = {"__name__": "hidden_item"}
    exec(compile(tree, path, "exec"), space)  # our own files
    return space["Item"]


def spoils_of(folder):
    space = {}
    with open(os.path.join(folder, "hidden", "spoils.py"), encoding="utf-8") as handle:
        exec(compile(handle.read(), "spoils.py", "exec"), space)  # our own files
    return space["RECORDS"], space["CODE"]


def stopped(item, path, repair):
    """The lines of the test file the tests stop at: those of the repair, or the others."""
    stops = []
    for name in unittest.defaultTestLoader.getTestCaseNames(item):
        if name.startswith("test_repair_") != repair:
            continue
        try:
            item(name).debug()
        except Exception as exc:
            stops.append(exc)
        if repair:
            stops += helpers.CASE.stops
    lines = set()
    for exc in stops:
        line, trace = 0, exc.__traceback__
        while trace:
            line = trace.tb_lineno if trace.tb_frame.f_code.co_filename == path else line
            trace = trace.tb_next
        lines.add(line)
    return lines


def judged(given, repair):
    """(the lines the tests stop at, the first line of the assertion that stops it alone or None)."""
    path = given["file"]
    lines = stopped(loaded(path), path, repair)
    places = {next((one for one in asserts(path) if one[0] <= line <= one[1]), None) for line in lines}
    if len(places) == 1 and None not in places:
        first = places.pop()[0]
        if not stopped(loaded(path, first), path, repair):
            return sorted(lines), first
    return sorted(lines), None


def main(argv):
    """OUT.json gets [what is wrong, or "" for the reference as it is, the lines its tests stop at, the one assertion]."""
    with open(argv[1], encoding="utf-8") as handle:
        given = json.load(handle)
    found = [(given["wrong"],) + judged(given, False)]
    if not given["wrong"]:
        bench = casebench.Bench(given["folder"], given["seed"], dt.datetime.fromisoformat(given["now"]), given["answer"],
                                given["repos"])
        kept = {}

        def keep(_, after):
            kept.update({name: "\n".join(conn.iterdump()) for name, conn in after.items()})

        bench.repaired(keep)
        for what, store, sql in [("", None, "")] + spoils_of(given["folder"])[0]:
            before, after = bench.connect(), {}
            for name, script in kept.items():
                after[name] = sqlite3.connect(":memory:")
                after[name].row_factory = sqlite3.Row
                after[name].executescript(script)
            if store:
                count = after[store].total_changes
                after[store].executescript(sql(after) if callable(sql) else sql)
                if after[store].total_changes == count:
                    raise SystemExit("%s: changes nothing" % what)
            helpers.CASE = Spoiled(bench, before, after)
            found.append((what,) + judged(given, True))
            for conn in list(before.values()) + list(after.values()):
                conn.close()
    with open(argv[0], "w", encoding="utf-8") as handle:
        json.dump(found, handle)


def problems(case, seed, now):
    """What the hidden tests of a case no longer catch. Nothing when all is well."""
    top, bad, hit = os.path.realpath(tempfile.mkdtemp(prefix="case-spoil.")), [], set()
    try:
        bench = casebench.Bench(case.pack.folder, seed, now, "", "")
        try:
            code = spoils_of(case.pack.folder)[1]
        except OSError:
            return ["no hidden/spoils.py"]
        for number, (what, path, old, new) in enumerate([("", None, None, None)] + code):
            repos = os.path.join(top, str(number))
            bench.reference_repos(repos)
            if path:
                with open(os.path.join(repos, path), encoding="utf-8") as handle:
                    text = handle.read()
                if text.count(old) != 1:
                    bad.append("%s: %s has it %d times: %s" % (what, path, text.count(old), old))
                    continue
                with open(os.path.join(repos, path), "w", encoding="utf-8") as handle:
                    handle.write(text.replace(old, new))
            given, out = os.path.join(top, "case.json"), os.path.join(top, "out.json")
            with open(given, "w", encoding="utf-8") as handle:
                json.dump({"file": case.test_file, "folder": case.pack.folder, "seed": seed, "now": now.isoformat(),
                           "answer": bench.reference_answer(), "repos": repos, "wrong": what}, handle)
            try:
                done = subprocess.run([sys.executable, os.path.abspath(__file__), out, given], capture_output=True, text=True,
                                      timeout=LIMIT, env=dict(os.environ, REPOS=repos, TZ="UTC", PYTHONDONTWRITEBYTECODE="1", **pinned_clock.env(now.isoformat()),
                                          PYTHONPATH=os.pathsep.join([pinned_clock.FOLDER] + [
                                              os.path.join(repos, repo) for repo in packs.REPOS])))
            except subprocess.TimeoutExpired:
                bad.append("%s: took longer than %s seconds" % (what or "the reference", LIMIT))
                continue
            if done.returncode:
                bad.append("%s: %s" % (what or "the reference", done.stderr.strip()[-600:]))
                continue
            with open(out, encoding="utf-8") as handle:
                for name, lines, alone in json.load(handle):
                    hit.add(alone)
                    if not name and lines:
                        bad.append("the reference fails at line %s" % lines)
                    elif name and not lines:
                        bad.append("passes: " + name)
        bad += ["nothing is stopped by line %d alone" % first for first, _ in asserts(case.test_file) if first not in hit]
    finally:
        shutil.rmtree(top, ignore_errors=True)
    return bad


if __name__ == "__main__":
    main(sys.argv[1:])
