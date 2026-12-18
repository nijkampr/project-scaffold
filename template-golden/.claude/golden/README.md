# Golden cases

A golden case is a task with a known good outcome, plus a script that tells you whether Claude reached it. Run the set after you change `CLAUDE.md`, an agent, a skill or a hook, or when a new Claude Code version arrives, to see what moved.

**This spends real tokens.** `run.sh` prints the cost cap first and refuses to run until you set `GOLDEN=1` (or pass `--yes`). Nothing in this folder runs by itself, and CI should not run it.

## Run it

```bash
.claude/golden/run.sh --list              # what would run and the cost cap, nothing is spent
GOLDEN=1 .claude/golden/run.sh            # every case
GOLDEN=1 .claude/golden/run.sh my-case    # one case
GOLDEN=1 .claude/golden/run.sh --repeat 5 my-case  # five runs, a summary per case
```

Each case runs in a throwaway git worktree of `HEAD`. Only committed files are in it, so commit your change to `CLAUDE.md` or an agent first, or the case tests the old one. Your working tree is not touched, and the worktree is removed afterwards. The run exits 1 when a case fails and prints where the answer was kept. A case that runs longer than `GOLDEN_TIMEOUT` seconds (default 600) is stopped with everything it started and counts as a FAIL (also when something kills the timer from outside: it starts again for the time that is left). Ctrl-C or `kill` stops the running case, removes its worktree and ends the run with exit 130 or 143, and the next case does not start. A kill the script cannot catch (`kill -9`, a power cut) can leave a stale worktree entry: `git worktree prune` clears it.

## A case

One folder per case in `.claude/golden/cases/`:

| File | Required | What it is |
|---|---|---|
| `prompt.md` | Yes | What you would type. It goes to `claude -p` on stdin. |
| `check.sh` | Yes | Exits 0 for a pass, 1 for a fail, and prints why. Runs in the worktree. |
| `setup.sh` | No | Runs in the worktree before the prompt: plant a bug, create a branch, add a file. |
| `budget` | No | Dollar cap for the case (`--max-budget-usd`). Default `GOLDEN_BUDGET` or 1.00. |
| `model` | No | Model for the case, for example `haiku`. Default `GOLDEN_MODEL`, else your Claude default. |
| `tools` | No | Comma separated tools the case may use. Default `Read,Grep,Glob`, so a case that edits or runs a command must say so. |

`check.sh` gets `GOLDEN_REPO` (your repo), `GOLDEN_WORKTREE` (its working folder), `GOLDEN_RESULT` (a file with Claude's final answer) and `GOLDEN_JSON` (the whole JSON answer, with the cost).

**Grading a case with a score.** A case that counts how much of a task was done can print one line of the form `SCORE <k>/<n> unproven <u>` in its `check.sh` (for example `echo "SCORE 4/6 unproven 0"`, k of n found, u claims that were not real). The runner shows that line next to PASS or FAIL, and with `--repeat N` (1 to 20, the cap printed first covers all N runs) it prints the score of every run and the median at the end. The line must be alone on its own line and exactly in that form. Decide pass or fail with the exit code as usual: a low fixed floor, so that only a broken run fails.

**Showing what an agent saw.** A case whose check looks at what a helper agent got in front of it can print `SEEN: <n>` (or `SEEN: unknown` when the run does not show it) and `READ: <n>`, each alone on its own line. The runner puts them on the PASS or FAIL line, before the score, and with `--repeat` it lists them per run (`seen by run: 2 unknown -`, a dash is a run that printed none). They are for reading only: pass or fail still comes from the exit code.

The tools are allowed without asking (`--permission-mode dontAsk`), so a case with `Bash` or `Edit` can run commands and change files. The worktree is a copy, not a sandbox: the commands run as you.

## Good checks

- Check a fact the answer must hold ("mentions the retry limit of 5"), a bound ("under 15 lines") or a state ("the tests in the worktree pass"). A check that only looks for the word "done" cannot fail.
- Plant something Claude has to find or avoid, in `setup.sh`, and check for it.
- Run a case twice before you trust it. Claude is not deterministic: a check that fails one run in five is too tight.

## The example

`cases/example-readonly-question/` is an example. It asks a read-only question and checks the answer is short and no file changed. It works in any repo and costs a few cents on Haiku. Replace it with a case of your own, or delete the folder.
