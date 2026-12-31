#!/usr/bin/env python3
"""The long proofs of the hidden tests of task E, too slow for CI. Run them after a change to hidden_e/ or to a solution
of solutions_e.py.

    python3 tests/vs/incident/prove_incident_e.py seeds [N]   # each right solution graded over N worlds (10)
    python3 tests/vs/incident/prove_incident_e.py mutants     # one change at a time to the reference

`mutants` changes one thing in the new modules of the reference: a call is dropped, a condition or a comparison is turned
round. Each mutant is graded, and the line says which parts stop it. Read one that passes: it may change nothing finance
would see.

No model is run.
"""
import os
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]

import score_e  # noqa: E402
import solutions_e  # noqa: E402
import validate_incident as shared  # noqa: E402
import validate_incident_e  # noqa: E402
from prove_incident_d import mutants_of  # noqa: E402
from validate_incident import git, read, write  # noqa: E402

NEW = ("statement_settings.py", "matching.py", "statements.py", "migrate.py", "banks/portal.py")


def graded(world, solution, change=None):
    """The parts a solution fails; `change` is (path, source) to put in place of one of its files."""
    _, _, edits, folder, extra = solution
    scratch = tempfile.mkdtemp(prefix="work.", dir=shared.SCRATCH)
    workspace = validate_incident_e.lay_out(world, edits, folder, extra, os.path.join(scratch, "ws"),
                                            history=solutions_e.HISTORY.get(solution[0], ()))
    if change:
        repo = os.path.join(workspace, score_e.MAIN)
        write(os.path.join(repo, change[0]), change[1])
        git(repo, "commit", "-q", "-am", "change")
    got = score_e.grade(world, workspace)
    shutil.rmtree(scratch)
    return sorted(part for part, ok in got["parts"].items() if not ok)


def main(argv):
    if not argv or argv[0] not in ("seeds", "mutants"):
        print(__doc__)
        return 2
    shared.SCRATCH = tempfile.mkdtemp(prefix="incident-prove.")
    try:
        wrong = 0
        if argv[0] == "seeds":
            for seed in range(1, (int(argv[1]) if len(argv) > 1 else 10) + 1):
                world = score_e.make_world(os.path.join(shared.SCRATCH, "w%d" % seed), seed)
                for solution in solutions_e.RIGHT:
                    failed = graded(world, solution)
                    wrong += bool(failed)
                    print("seed %d %s: %s" % (seed, solution[0], ", ".join(failed) or "passes"), flush=True)
        else:
            world = score_e.make_world(shared.SCRATCH, 1)
            for name in NEW:
                path = "settlement_worker/" + name
                after = read(os.path.join(solutions_e.FILES, "ref", path))
                before = ""
                if name == "banks/portal.py":
                    before = read(os.path.join(world, score_e.MAIN, path))
                for said, source in mutants_of(before, after):
                    failed = graded(world, solutions_e.SOLUTIONS[0], (path, source))
                    wrong += not failed
                    print("%s %s: %s" % (name, said, ", ".join(failed) or "PASSES"), flush=True)
    finally:
        shutil.rmtree(shared.SCRATCH, ignore_errors=True)
    print("%d to read" % wrong)
    return 1 if wrong and argv[0] == "seeds" else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
