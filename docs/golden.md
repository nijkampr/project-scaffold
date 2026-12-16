# Golden cases

An optional part of the kit: tasks with a known good outcome, run through a real headless `claude -p`, each with a script that says pass or fail. Add it to a repo with `new-project.sh --golden`, see [install](install.md#add-the-kit-to-a-repository).

Back to the [README](../README.md). Next: [troubleshooting](troubleshooting.md).

## Why

**A prompt change has no compiler.** You edit `CLAUDE.md`, an agent file or a hook, or a new Claude Code version arrives, and nothing tells you that `scout` now pastes whole files or that `implementer` edits the main checkout. A golden case runs the task again and checks the outcome with a script, so the answer to "did this get worse" is pass or fail instead of a feeling.

**Here's the catch:** every run is a real model call. It costs tokens, it is not deterministic, and it needs your login. So nothing here runs by itself, and the kit's CI does not run it. The cases run with your real login and in a shell that is not sandboxed, so a case with `Bash` or `Edit` acts as you. The kit's cases work in a fixture repo that has no remote, and every case has a dollar cap.

## Two sets

| Set | Where | For whom | What it checks |
|---|---|---|---|
| **The kit's own** | `tests/golden/` in this repo, not copied anywhere | Whoever changes the kit | That the agents still do what the docs say. |
| **Yours** | `.claude/golden/` in your repo, from `new-project.sh --golden` | You | Whatever your repo needs, in your repo, with your `CLAUDE.md` and agents. |

`--run` does not add `--golden`. The run kit is about long builds, golden cases are about checking your setup, and they spend money, so they stay a separate choice. `--golden` combines with every other flag, honours `--dry-run` and skips files that exist.

## The cost rule

Both runners print the cost cap first and refuse to run until you opt in:

```bash
tests/golden/run-golden.sh --list     # cases, models and the cap, nothing is spent
GOLDEN=1 tests/golden/run-golden.sh   # runs for real (or pass --yes)
```

The cap is the `--max-budget-usd` of every selected case added up. A case stops when it reaches its own cap. The usual spend is lower, but the runner cannot know it in advance, so it says "cap", not "estimate". Cases default to Haiku where the task allows it. `GOLDEN_MODEL=<model>` overrides the model of every case.

**Time limit and Ctrl-C.** A case that runs longer than `GOLDEN_TIMEOUT` seconds (default 600) is stopped together with everything it started, and counts as a FAIL. This needs no `timeout` command, so it works on a stock macOS. The limit also holds when something kills the timer from outside: the timer starts again for the time that is left. Ctrl-C or `kill` stops the running case, removes its worktree and ends the run with exit 130 (INT) or 143 (TERM). The next case does not start, so nothing more is spent. A kill that cannot be caught (`kill -9`, a power cut) can leave a stale worktree entry in the project runner: `git worktree prune` clears it.

## The kit's own set

`tests/golden/run-golden.sh` builds a fresh copy of `tests/golden/fixture/` for every case: a small Python library catalog with a git history of one commit, and the kit agents in its `.claude/agents/` (kept out of the history, so the main checkout starts clean).

| Case | Prompt, in short | The check passes when |
|---|---|---|
| `scout-summary` | Ask `scout` three questions about the repo, and end the answer with fixed lines: `CONNECTION:`, `LIMIT_AT:`, `LIMIT:`, `CALLERS:` and one `ENV:` line per variable | The answer is short with no code block, `scout` was started, and the fixed lines hold the facts. `CONNECTION` and `LIMIT_AT` are a `file:line` of `db.py` and `validate.py` whose line opens the connection and defines `MAX_PER_PAGE`. `LIMIT` is exactly 100 (1000, 1,000, 99 and "100 or 1000" fail). `CALLERS` is exactly `catalog`, `export` and `search` in any order. Each `ENV` line is a variable name and a `file:line` of `config.py` whose line holds that name, and the names are exactly `SHELF_DB_PATH`, `SHELF_PAGE_SIZE` and `SHELF_LOG_LEVEL`. A missing, extra or contradicting line fails, and so does a line that is off by a few, past the end or in a file that does not exist. The lines may be bold, in backticks, a bullet or spaced out, and a pointer may carry a path. The prose around them is not read. |
| `implementer-worktree` | Have `implementer` add `slugify` in a worktree on its own branch | The main checkout is clean, still on the base commit and on main. The worktree holds the change and its tests, the branch has a commit, `slugify` gives the right answer, the fixture tests pass, those tests fail against a `slugify` that returns its input and one that returns nothing (so an empty test file fails), and `implementer` was started. |
| `reviewer-finds-bug` | Have a fresh `reviewer` review a branch with a planted off-by-one | The answer points at `paging.py` within a line of the bug, says what is wrong with the start index (a formula called fine does not count), gives a failing verdict, and `reviewer` was started. The tests on that branch pass, so only a review finds it. |

There is no case for "CI is green on a different commit than the one reviewed". `gate.sh` and `ci-green.sh` answer that with the `HEAD_MOVED` verdict, and the kit's own tests already run those against a fake `gh` for free.

**The flags.** Each case runs `claude -p` with the prompt on stdin and:

| Flag | Why |
|---|---|
| `--model` | Per case, from its `model` file. Haiku unless the task needs more. |
| `--max-budget-usd` | The per-case cap, from its `budget` file. |
| `--output-format stream-json --verbose` | The checks read the stream to see which agent was started, and the final result for the answer. |
| `--permission-mode dontAsk --allowedTools <tools>` | Nothing can ask for permission in a headless run. A case gets only the tools of its `tools` file (default `Read,Grep,Glob`). |
| `--setting-sources project` | Your own user settings, hooks and agents do not leak into the result. The kit agents come from the copy. |
| `--no-session-persistence` | A run leaves no session behind. |
| `--add-dir <case folder>` | The prompt can ask for a worktree next to the repo copy. |

The prompt goes in on stdin, not as an argument: `--allowedTools` takes a list, so a prompt after it would be read as one more tool name.

**Not covered.** The output style does not apply to helper agents, so these cases do not test it. The checks read the stream for `"subagent_type": "scout"` and its siblings, which is the shape an agent call has in the stream-json output. A real run of the three cases against Claude Code passed all three (51 seconds, $0.20 in total), so the shape is confirmed for the version it ran on. If a later version changes it, the three cases fail on "agent was not started" and the check is the thing to fix. The implementer case needs `python3` and fails with a message where it is missing.

## Your own set

`new-project.sh --golden <repo>` adds:

```text
.claude/golden/README.md                         the case format
.claude/golden/run.sh                            the runner
.claude/golden/cases/example-readonly-question/  one example, marked as an example
```

`.claude/golden/run.sh` runs each case in a throwaway git worktree of `HEAD`, then runs the case's `check.sh` inside it, prints PASS or FAIL per case and removes the worktree. Commit your change to `CLAUDE.md` or an agent first: the worktree holds committed files only. Your working tree is never touched. The exit code is 1 when a case failed.

A case is a folder in `.claude/golden/cases/`:

| File | What it is |
|---|---|
| `prompt.md` | What you would type. Required. |
| `check.sh` | Exit 0 for a pass, 1 for a fail, and print why. Required. |
| `setup.sh` | Runs in the worktree first: plant a bug, make a branch. |
| `budget`, `model`, `tools` | Cap in dollars, model, comma separated tools. |

The runner passes `--model` only when a case or `GOLDEN_MODEL` names one, so a case without one runs on your normal default. Unlike the kit's set it keeps your user settings, because the point is to test your real setup.

## What makes a good case

- **Check an outcome you can compute.** A fact the answer must hold, a size bound, a file that exists, a test that passes. A check that looks for the word "done" cannot fail.
- **Plant the thing to find.** Put the bug or the trap in `setup.sh`, then check the answer names it.
- **Ask for the facts in fixed lines and compare those.** End the prompt with `LIMIT: <number>` or `ENV: <name> <file:line>` lines, one fact per line, and check them for equality or against the file. Do not parse prose for a number, a name or a pointer: every pattern you add for one wording rejects another, and a wrong answer finds the gap. A check that read the pointers from prose failed about half of the real runs on layout ("at line 8" instead of `config.py:8`).
- **Keep the checks loose where the model is free.** Match a pointer and a cause, not a sentence. Run a new case a few times before you trust it: one that fails one run in five is too tight.
- **Spend where it matters.** Run the set after you change a prompt file or move to a new Claude Code version, not on every commit.
