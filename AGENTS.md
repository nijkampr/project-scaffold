# Working on this repo

Rules for an agent or a person changing the kit itself. This file is read by agents, so it holds rules only. The detail is in [CONTRIBUTING.md](CONTRIBUTING.md) and `docs/`. To use the kit, start at the [README](README.md).

## What this repo is

A starter kit that other people install. Keep every doc and comment generic: no personal names, no real machine paths or user names, no private project names in anything you push.

## Checks

- `bash tests/run-tests.sh` runs the scripts, hooks and status line against a fake `gh`. CI runs it.
- `bash tests/check-docs.sh` checks the docs. CI runs it.
- `bash tests/run-linux.sh` runs the suite in Ubuntu containers. It is optional and needs podman or docker.
- `bash tests/golden/run-golden.sh` and `bash tests/vs/run-vs.sh` run a real model and spend money. CI never runs them.

## Test rules

- Every test run has a time limit. In `tests/run-tests.sh` use the `lim` helper, never a bare `timeout`. From a script, run `timeout 540 bash tests/run-tests.sh`.
- Never run `install.sh` or `new-project.sh` against your real home folder or a real repo. Use a throwaway `HOME` and a throwaway target folder.
- Write the failing test first, then the code. For a new guard, remove the guard in a scratch copy and check that a case fails.
- Paid model runs (`tests/golden/`, `tests/vs/`) need a budget agreed beforehand. A builder or a reviewer never starts one.

## Writing rules

`tests/check-docs.sh` enforces these:

- No em dash and no en dash.
- Write "helper agents", not the older word for them. The other banned words are listed in the header of `tests/check-docs.sh`.
- Every bullet in `CHANGELOG.md` ends in its pull request number, like `(#81)`.
- Docs for users do not name the maintainer scripts. Those stay in `CONTRIBUTING.md` and this file.

Plain, direct wording. No sign-off line of any tool in a commit message, tag or pull request text.

## How a change gets in

1. Every change goes through a pull request. Docs and a changelog line are in the same pull request as the code.
2. The builder pushes a branch and opens the pull request. It does not merge.
3. A fresh reviewer that did not see the build reviews the pull request, with a verdict per persona lens. It runs in parallel with CI. After fixes, a new reviewer does the next round.
4. Merge only when CI is green and the review passed. Run the gate on the head commit first: `CI_CHECK=ci-ok bash template-run/.claude/gate.sh <pr> <head sha>`. Then `gh pr merge <pr> --squash --match-head-commit <head sha>`. The coordinating session merges, a builder or reviewer never does.
5. Bring a branch up to date with a merge commit. No rebase, no force push.
6. A change under `.github/` gets a person's look before the merge: the gate cannot see it.

The roles are in `kit/agents/implementer.md` and `kit/agents/reviewer.md`. The run kit is explained in [docs/run-kit.md](docs/run-kit.md).
