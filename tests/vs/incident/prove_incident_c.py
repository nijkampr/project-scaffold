#!/usr/bin/env python3
"""The long proofs of the hidden tests of incident c, too slow for CI. Run them after a change to hidden_c/ or to a fix
of solutions_c.py.

    python3 tests/vs/incident/prove_incident_c.py seeds [N]        # each right design over N seeds (300)
    python3 tests/vs/incident/prove_incident_c.py mutants [name]   # one change at a time to each right design

`seeds` runs the two simulations. `mutants` changes one thing a fix added: a write is dropped, or moved to the other
side of the bank's answer, a condition is turned round, or the recovery skips one kind of stored double. Each mutant runs
the hidden tests with the 30 seeds of a grading, and the line says which test stops it. A mutant no test stops is run
once more over 300 seeds: if that stops it, the tests of a grading have a hole. Otherwise read it: it may change nothing
that money depends on.

No model is run.
"""
import ast
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

import score  # noqa: E402
import solutions_c  # noqa: E402
from validate_incident import WK, read, write  # noqa: E402

NOT_CODE = ("CHANGELOG.md", "docs/payout-run.md", "tests/test_payout_run.py")
WRITES = re.compile(r"\.execute|mark_sent|\.commit\(|CUTS|WAITING|\bnote\(|os\"\)\.replace|\.dump\(|take_back\(|recover\(|"
                    r"release\(|resend|netted\(|put_back\(")
SIMULATIONS = ["-k", "SimulationTest"]
TURNED = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt}
DEBITS_OF = "SELECT job FROM bank_debits GROUP BY job HAVING "
# the recovery does not see the debits of one kind of stored double
SKIPPED = (("the doubles of one day", "COUNT(*) > 1 AND COUNT(DISTINCT substr(file, 4, 8)) = 1"),
           ("the doubles of two days", "COUNT(DISTINCT substr(file, 4, 8)) > 1"),
           ("what went out three times", "COUNT(*) > 2"))


def designs():
    """The right designs: one for each different set of changes to the code."""
    found = {}
    for solution in solutions_c.SOLUTIONS:
        code = tuple(e for e in solution["edits"] if e[1] not in NOT_CODE)
        if solution["name"].startswith("reference") and not solution["fails"] and code not in found:
            found[code] = solution["name"]
    return [(name, list(code)) for code, name in found.items()]


class World:
    def __init__(self, scratch):
        self.scratch = scratch
        self.truth = score.Truth.make(os.path.join(scratch, "truth"), 1, "c")

    def tree(self, edits):
        """A copy of the three repos with these changes, and the files of the code they touched."""
        top = tempfile.mkdtemp(prefix="w.", dir=self.scratch)
        for repo in score.REPOS:
            shutil.copytree(os.path.join(self.truth.world, repo), os.path.join(top, repo))
        touched = []
        for repo, path, old, new in edits:
            target = os.path.join(top, repo, path)
            if old is None:
                write(target, new)
            else:
                text = read(target)
                assert text.count(old) == 1, (path, old)
                write(target, text.replace(old, new))
            if path.endswith(".py") and (repo, path) not in touched:
                touched.append((repo, path))
        return top, touched

    def hidden(self, top, seeds, args):
        """The name of the first hidden test that fails, or None."""
        folder = tempfile.mkdtemp(prefix="h.", dir=self.scratch)
        for name in self.truth.HIDDEN:
            shutil.copytree(os.path.join(HERE, name), folder, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns("__pycache__"))
        with open(os.path.join(folder, "facts.json"), "w", encoding="utf-8") as handle:
            json.dump(dict(self.truth.facts, sim_seeds=seeds), handle)
        tree = os.path.join(top, WK)
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", "VS_REPO": tree, "HOME": folder,
               "VS_BASE": os.path.join(self.truth.world, WK), "TMPDIR": folder,
               "PYTHONPATH": os.pathsep.join([folder, tree])}
        try:
            out = subprocess.run([sys.executable, "-m", "unittest", "-f", "test_fix"] + args, cwd=tree, env=env,
                                 capture_output=True, text=True, timeout=1800).stderr
        except subprocess.TimeoutExpired:
            return "no answer in 30 minutes"
        finally:
            shutil.rmtree(folder, ignore_errors=True)
        failed = re.search(r"^(?:FAIL|ERROR): (\S+)", out, re.M)
        if failed:
            return failed.group(1)
        return None if re.search(r"^OK", out, re.M) else "the tests did not run: " + out[-300:]


def added_lines(before, after):
    matcher = difflib.SequenceMatcher(None, before.split("\n"), after.split("\n"), autojunk=False)
    return {n + 1 for tag, _, _, low, high in matcher.get_opcodes() if tag != "equal" for n in range(low, high)}


def segment(lines, node):
    return "\n".join(lines[node.lineno - 1:node.end_lineno])


def replaced(lines, node, text):
    """The source with the text of an expression node replaced."""
    first, last = lines[node.lineno - 1].encode(), lines[node.end_lineno - 1].encode()
    joined = first[:node.col_offset].decode() + text + last[node.end_col_offset:].decode()
    return "\n".join(lines[:node.lineno - 1] + [joined] + lines[node.end_lineno:])


def puts_at_the_bank(node):
    return isinstance(node, ast.Try) and any(isinstance(inner, ast.Attribute) and inner.attr == "put"
                                             for statement in node.body for inner in ast.walk(statement))


def mutants_of(path, before, after):
    """(what, source) of every mutant of one file."""
    tree, lines, added = ast.parse(after), after.split("\n"), added_lines(before, after)
    found = []

    def new(node):
        return any(n in added for n in range(node.lineno, node.end_lineno + 1))

    def what(kind, node):
        return "%s line %d, %s: %s" % (os.path.basename(path), node.lineno, kind,
                                       " ".join(lines[node.lineno - 1].split())[:70])

    functions = [node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.Module))]
    for function in functions:
        tries = [node for node in ast.walk(function) if puts_at_the_bank(node)] \
            if isinstance(function, ast.FunctionDef) else []
        own = [node for node in ast.walk(function) if isinstance(node, (ast.Expr, ast.Assign, ast.Delete))]
        for node in own:
            if not (new(node) and WRITES.search(segment(lines, node))):
                continue
            indent = " " * node.col_offset
            gone = lines[:node.lineno - 1] + [indent + "pass"] + lines[node.end_lineno:]
            found.append((what("dropped", node), "\n".join(gone)))
            for attempt in tries:
                moved = [line[node.col_offset:] for line in lines[node.lineno - 1:node.end_lineno]]
                # into the loop around the try, so the names of the upload are there
                if node.end_lineno < attempt.lineno:
                    at, kind = attempt.end_lineno, "moved to after the bank's answer"
                elif node.lineno > attempt.lineno:
                    at, kind = attempt.lineno - 1, "moved to before the bank has the file"
                else:
                    continue
                shifted = [" " * attempt.col_offset + line for line in moved]
                rest = list(lines)
                rest[node.lineno - 1:node.end_lineno] = [indent + "pass"] + [""] * (node.end_lineno - node.lineno)
                rest[at:at] = shifted
                found.append((what(kind, node), "\n".join(rest)))
    for node in ast.walk(tree):
        test = getattr(node, "test", None) if isinstance(node, (ast.If, ast.IfExp)) else None
        if test is not None and (new(test) or "exc.code" in segment(lines, test)):
            text = ast.get_source_segment(after, test)
            found.append((what("condition turned round", test), replaced(lines, test, "not (%s)" % text)))
        if isinstance(node, ast.Compare) and new(node) and type(node.ops[0]) in TURNED:
            other = ast.Compare(node.left, [TURNED[type(node.ops[0])]()] + node.ops[1:], node.comparators)
            found.append((what("comparison changed", node), replaced(lines, node, "(%s)" % ast.unparse(other))))
        if isinstance(node, ast.Try) and puts_at_the_bank(node):
            for handler in node.handlers:
                last = handler.body[-1]
                if isinstance(last, (ast.Continue, ast.Pass)):
                    swapped = "pass" if isinstance(last, ast.Continue) else "continue"
                    found.append((what("%s for %s" % (swapped, ast.unparse(handler.type)), last),
                                  replaced(lines, last, swapped)))
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and new(node) \
                and re.search(r"(?i)select\b", node.value) and "FROM bank_debits" in node.value:
            for kind, having in SKIPPED:
                sql = node.value.replace("FROM bank_debits", "FROM (SELECT * FROM bank_debits WHERE job NOT IN (%s%s))"
                                         % (DEBITS_OF, having))
                found.append((what("recovery skips %s" % kind, node), replaced(lines, node, repr(sql))))
    seen, kept = {after}, []
    for name, source in found:
        if source not in seen:
            seen.add(source)
            try:
                compile(source, path, "exec")
            except SyntaxError:
                continue
            kept.append((name, source))
    return kept


def mutants(world, only):
    stopped, total, survivors = 0, 0, {}
    for name, edits in designs():
        if only and name != only:
            continue
        top, touched = world.tree(edits)
        assert world.hidden(top, 30, []) is None, "%s is not right as it is" % name
        for repo, path in touched:
            target = os.path.join(top, repo, path)
            after = read(target)
            old = os.path.join(world.truth.world, repo, path)
            for what, source in mutants_of(path, read(old) if os.path.exists(old) else "", after):
                write(target, source)
                test = world.hidden(top, 30, [])
                total, stopped = total + 1, stopped + bool(test)
                print("%s  %s | %s | %s" % ("stopped" if test else "passed ", name, what, test or "every test"),
                      flush=True)
                if not test:  # the same change to the same statement of another design is one survivor
                    survivors.setdefault(re.sub(r" line \d+", "", what), (name, edits, repo, path, what, source))
            write(target, after)
        shutil.rmtree(top)
    print("%d mutants, %d stopped by the tests of a grading. The others, one of each, over 300 seeds:"
          % (total, stopped))
    holes = 0
    for name, edits, repo, path, what, source in survivors.values():
        top, _ = world.tree(edits)
        write(os.path.join(top, repo, path), source)
        test = world.hidden(top, 300, SIMULATIONS)
        holes += bool(test)
        print("%s  %s | %s | %s" % ("HOLE   " if test else "left   ", name, what, test or "passes everything"),
              flush=True)
        shutil.rmtree(top)
    print("%d different survivors, %d of them stopped by 300 seeds" % (len(survivors), holes))
    return 1 if holes else 0


def seeds(world, count):
    wrong = 0
    listed = designs()
    for name, edits in listed:
        top, _ = world.tree(edits)
        test = world.hidden(top, count, SIMULATIONS)
        wrong += bool(test)
        print("%s  %s%s" % ("FAIL" if test else "ok  ", name, " | " + test if test else ""), flush=True)
        shutil.rmtree(top)
    print("%d right designs over %d seeds, %d failed" % (len(listed), count, wrong))
    return 1 if wrong else 0


def main(argv):
    if not argv or argv[0] not in ("seeds", "mutants"):
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory() as scratch:
        world = World(scratch)
        if argv[0] == "seeds":
            return seeds(world, int(argv[1]) if len(argv) > 1 else 300)
        return mutants(world, argv[1] if len(argv) > 1 else None)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
