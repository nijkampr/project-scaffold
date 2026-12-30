#!/usr/bin/env python3
"""The long proofs of the hidden tests of incident d, too slow for CI. Run them after a change to hidden_d/ or to a fix
of solutions_d.py.

    python3 tests/vs/incident/prove_incident_d.py seeds [N]   # each right design graded over N worlds (10)
    python3 tests/vs/incident/prove_incident_d.py mutants     # one change at a time to the reference fix

`mutants` changes one thing the reference fix added to transfers.py: a write or a call is dropped, a condition or a
comparison is turned round. Each mutant is graded, and the line says which hidden test stops it. Read one that passes:
it may change nothing a shopper or finance would see.

No model is run.
"""
import ast
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

import score  # noqa: E402
import solutions_d  # noqa: E402
import validate_incident as shared  # noqa: E402
import validate_incident_d  # noqa: E402
from prove_incident_c import TURNED, added_lines, replaced  # noqa: E402
from validate_incident import git, read, write  # noqa: E402

CO = score.CO
CODE = solutions_d.CODE


def graded(truth, solution, values, change=None):
    """The hidden tests that fail on the tree of a solution, `change` being the source to put in place of transfers.py."""
    folder = os.path.join(shared.SCRATCH, "w")
    workspace = shared.lay_out(truth, solution, values, folder)[0]
    if change is not None:
        write(os.path.join(workspace, CO, CODE), change)
        git(os.path.join(workspace, CO), "commit", "-q", "-am", "change")
    work = tempfile.mkdtemp(prefix="work.", dir=shared.SCRATCH)
    _, ran, _ = score.grade_fix(truth, workspace, work)
    shutil.rmtree(folder)
    shutil.rmtree(work)
    return ran["hidden_failed"] + ([ran["note"]] if ran["note"] else [])


def mutants_of(before, after):
    """(what, source) of every mutant of the lines the fix added."""
    tree, lines, added = ast.parse(after), after.split("\n"), added_lines(before, after)
    found = []
    for node in ast.walk(tree):
        if getattr(node, "lineno", None) not in added:
            continue
        said = "line %d: %s" % (node.lineno, " ".join(lines[node.lineno - 1].split())[:70])
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            gone = lines[:node.lineno - 1] + [" " * node.col_offset + "pass"] + lines[node.end_lineno:]
            found.append(("dropped, " + said, "\n".join(gone)))
        if isinstance(node, ast.If):
            text = ast.get_source_segment(after, node.test)
            found.append(("condition turned round, " + said, replaced(lines, node.test, "not (%s)" % text)))
        if isinstance(node, ast.Compare) and type(node.ops[0]) in TURNED:
            other = ast.Compare(node.left, [TURNED[type(node.ops[0])]()] + node.ops[1:], node.comparators)
            found.append(("comparison changed, " + said, replaced(lines, node, "(%s)" % ast.unparse(other))))
    return found


def main(argv):
    if not argv or argv[0] not in ("seeds", "mutants"):
        print(__doc__)
        return 2
    shared.SCRATCH = tempfile.mkdtemp(prefix="incident-prove.")
    try:
        wrong = 0
        if argv[0] == "seeds":
            count = int(argv[1]) if len(argv) > 1 else 10
            right = [s for s in solutions_d.SOLUTIONS if s["name"].startswith("reference") and not s["fails"]]
            for seed in range(1, count + 1):
                truth = score.Truth.make(os.path.join(shared.SCRATCH, "truth%d" % seed), seed, "d")
                values = validate_incident_d.ids_of(truth)
                for solution in right:
                    failed = graded(truth, solution, values)
                    wrong += bool(failed)
                    print("%s  seed %d %s %s" % ("FAIL" if failed else "ok  ", seed, solution["name"],
                                                 ", ".join(failed)), flush=True)
            print("%d right designs over %d worlds, %d failed" % (len(right), count, wrong))
        else:
            truth = score.Truth.make(os.path.join(shared.SCRATCH, "truth"), 1, "d")
            values = validate_incident_d.ids_of(truth)
            reference = solutions_d.SOLUTIONS[0]
            before = read(os.path.join(truth.world, CO, CODE))
            after = before
            for repo, path, old, new in reference["edits"]:
                if (repo, path) == (CO, CODE):
                    after = after.replace(old, new)
            found = mutants_of(before, after)
            for what, source in found:
                failed = graded(truth, reference, values, source)
                wrong += not failed
                print("%s  %s | %s" % ("stopped" if failed else "passed ", what, ", ".join(failed)), flush=True)
            print("%d mutants, %d passed every hidden test" % (len(found), wrong))
        return 1 if wrong else 0
    finally:
        shutil.rmtree(shared.SCRATCH, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
