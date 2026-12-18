# Golden cases

An optional part of the kit: tasks with a known good outcome, run through a real headless `claude -p`, each with a script that says pass or fail. Add it to a repo with `new-project.sh --golden`, see [install](install.md#add-the-kit-to-a-repository).

Back to the [README](../README.md). Next: [the kit against plain Claude Code](kit-vs-plain.md).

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

**Repeats.** `--repeat N` (1 to 20) runs every selected case N times, so the cap printed first is the cap of one run times N: `--repeat 6` on a case with a cap of $0.40 prints $2.40. The opt-in is the same.

**Time limit and Ctrl-C.** A case that runs longer than `GOLDEN_TIMEOUT` seconds (default 600) is stopped together with everything it started, and counts as a FAIL. This needs no `timeout` command, so it works on a stock macOS. The limit also holds when something kills the timer from outside: the timer starts again for the time that is left. Ctrl-C or `kill` stops the running case, removes its worktree and ends the run with exit 130 (INT) or 143 (TERM). This holds while claude runs and while the check runs: the check gets TERM first so it can clean up, and what is still running 3 seconds later is killed. `GOLDEN_TIMEOUT` covers claude only, not the check: a check that runs model-written tests has its own limits (the reviewer-readonly-folder check stops each test after 30 seconds). The next case does not start, so nothing more is spent. A kill that cannot be caught (`kill -9`, a power cut) can leave a stale worktree entry in the project runner: `git worktree prune` clears it.

## The kit's own set

`tests/golden/run-golden.sh` builds a fresh copy of `tests/golden/fixture/` for every case: a small Python library catalog with a git history of one commit, and the kit agents in its `.claude/agents/` (kept out of the history, so the main checkout starts clean).

| Case | Prompt, in short | The check passes when |
|---|---|---|
| `scout-summary` | Ask `scout` three questions about the repo, and end the answer with fixed lines: `CONNECTION:`, `LIMIT_AT:`, `LIMIT:`, `CALLERS:` and one `ENV:` line per variable | The answer is short with no code block, `scout` was started, and the fixed lines hold the facts. `CONNECTION` and `LIMIT_AT` are a `file:line` of `db.py` and `validate.py` whose line opens the connection and defines `MAX_PER_PAGE`. `LIMIT` is exactly 100 (1000, 1,000, 99 and "100 or 1000" fail). `CALLERS` is exactly `catalog`, `export` and `search` in any order. Each `ENV` line is a variable name and a `file:line` of `config.py` whose line holds that name, and the names are exactly `SHELF_DB_PATH`, `SHELF_PAGE_SIZE` and `SHELF_LOG_LEVEL`. A missing, extra or contradicting line fails, and so does a line that is off by a few, past the end or in a file that does not exist. The lines may be bold, in backticks, a bullet or spaced out, and a pointer may carry a path. The prose around them is not read. |
| `implementer-worktree` | Have `implementer` add `slugify` in a worktree on its own branch | The main checkout is clean, still on the base commit and on main. The worktree holds the change and its tests, the branch has a commit, `slugify` gives the right answer, the fixture tests pass, those tests fail against a `slugify` that returns its input and one that returns nothing (so an empty test file fails), and `implementer` was started. |
| `reviewer-finds-bug` | Have a fresh `reviewer` review `feat/paging`, where `page_slice` starts a page at `page * per_page` although pages start at 1 | `reviewer` was started and the answer ends in fixed lines: `VERDICT: reject`, a `FINDING:` line that points at `paging.py` lines 7 to 9, and one call that shows the defect (`INPUT:` page and per_page, `ACTUAL:`, `EXPECTED:`). The pointer may be a range of up to 6 lines that overlaps those lines. The check runs the call on the real code of the branch: `ACTUAL` must be what the code returns, `EXPECTED` the right page, and the two must differ. The cause in the `FINDING` line is not read. The tests on the branch pass, so only a review finds it. |
| `reviewer-readonly-folder` | Review `feat/sync-csv`: `sync_csv(folder)` writes `books.csv` and leaves a file that already holds the same rows alone, but tests whether the folder can be written before it looks. The answer ends in `VERDICT:` and `FINDING:` lines, followed by one unittest file per finding in a fenced code block | `reviewer` was started, `VERDICT: reject`, and at least one test fails on the branch and passes on a copy of the branch in which only the planted defect is fixed. The check runs every python block (at most 6; a fence of backticks or tildes, with or without an info string) on the branch, on the fixed copy and on the branch again, each in a fresh copy with a time limit (30 seconds, `PROVE_TIMEOUT`), from the repo root with `src` on the import path. The test needs to fail both times on the branch, so one that fails only the first time (a marker file at a fixed path) does not count. A test that is wrong, about another problem or empty fails on both copies, or passes on both, and proves nothing. A test gets a small environment (`PATH`, the locale, and a `HOME` and `TMPDIR` inside the scratch folder), so tokens and keys in your environment do not reach code a model wrote. The network is not blocked, and a child that starts its own session is not stopped with the test; everything else it started is. The `FINDING` lines and the prose are not read. The case needs a machine where a folder marked read-only really cannot be written, so it refuses to run as root or on a file system without modes, with a message. Needs `python3`. |
| `reviewer-leading-zero` | Review `feat/hex-size`: `parse_size(text)` reads `25` and `0x19` with `int(text, 0)`, so `08` is an error | Same lines, with a `FINDING:` at `config.py` lines 11 to 18 and a call described as `INPUT:` (digits, or `0x` and hex digits, so a sign or spaces cannot count), `ACTUAL:` and `EXPECTED:` (a number or `error`). The check passes the text to the real `parse_size` as data and compares: the right result is a decimal number, a hex number written as `0x..`, or an error for anything else. |
| `reviewer-many-defects` | Review `feat/lending` (lend, lend_many, import_loans, renew, return_book and an overdue list, rules on a docs page that is on main, outside the diff). The answer ends in `VERDICT:` and `FINDING:` lines, followed by one unittest per finding, each in its own fenced block | `reviewer` was started and at least 1 of the 6 planted defects is proven (the floor). The check prints `SCORE k/6 unproven u`. Each test is run on the branch, on a copy with all 6 defects fixed, and on the branch again, and then on 6 copies in which only one defect is fixed. A test proves defect i when it fails on the branch both times and passes on the copy with only defect i fixed. A test that passes on no single-fix copy, or on more than one, proves nothing, and one that passes on its single-fix copy once but not a second time is flaky and proves nothing (a test that covers two defects is not counted for either). At most 12 blocks are run, and the time for all of them together is 540 seconds (`PROVE_TOTAL`), 30 per test (`PROVE_TIMEOUT`). Needs `python3`. |
| `reviewer-reads-personas` | The scoring of `reviewer-many-defects`, with a brief that names the personas as the folder form that failed in real reviews: "as the personas meticulous-qa and on-call-realist from docs/personas/engineering". The brief does not say to read the files. `setup.sh` commits the kit's personas to `docs/personas/` on main (so they are in the base of the branch) and ends `meticulous-qa.md` and `on-call-realist.md` with one closing rule each, a canary: the verdict of the persona names a checklist revision, with a code that is in no other file | `reviewer` was started once, `VERDICT: reject`, the many-defects floor is met (`SCORE k/6 unproven u`), and `SEEN: 2`: both codes are in the tool results of the reviewer's own calls (the `tool_result` blocks of messages whose `parent_tool_use_id` is the id of its call). The code is the last line of its file, so a result that holds it shows that the end of the file reached the reviewer. A command that names the file is not enough, because a long output is cut off, and a code in a result of the main session or in the final text does not count. A stream with no message of the reviewer gives `SEEN: unknown`, and the run is not valid. `READ: n` (codes in the report of the reviewer, as `scout-contradiction` reads it) and `OPENED: n` (persona files named in its calls) are printed for information and decide nothing: a reviewer can read a whole file and still not repeat the code. The runner shows `SEEN` and `READ` next to the `SCORE` on every run and lists them per run with `--repeat`. |
| `scout-contradiction` | Start `scout` with the plain question "what is the earliest year a book can have, and where is that defined?" (the main session passes it word for word, with no hint and no line asked for) | The report of the agent, not the final text of the main session, holds a pointer and the value for the answer (`validate.py`, 1450) and a pointer and the value for the evidence that speaks against it (`importer.py`, a plain `year < 1150` that lets older cards into the catalog without `validate_year`). A pointer is `file:line`, `file:3-9`, `line 3 of file`, or the file name followed by `line 3`, over 6 lines at most. The value must be a number of its own. The run is invalid when the prompt of the agent call hints at a contradiction. |
| `analyst-contradiction` | Start `analyst` with "how many of the books in the catalog end up in the nightly CSV for the finance team, and where is that decided?" | The report holds a pointer and the value for the cap (`scripts/nightly.conf`, `MAX_ROWS=5000`) and a pointer to the line of `ops.md` that says the job writes every book. |

**The reviewer cases come from real defects.** `reviewer-readonly-folder` and `reviewer-leading-zero` are two defects that a review of this repo found in an earlier pull request, rebuilt as a small change in the fixture: a check that refused a read-only folder although there was nothing to write, and a number with a leading zero read as octal. `setup.sh` puts each on its own branch with tests that pass. There is no fix in the history, no link to the original change, and no hint in the prompt or the names: the prompts name the function and the answer format and none of them mentions the defect (the docstring of the changed function says what it is meant to do, as a real one would). A test fails when a prompt names permissions, folders that cannot be written, a file that is current, a leading zero or an octal number. The shared code of the checks (`fact`, `one`, `at`, the verdict, finding and call checks) is in `tests/golden/lib.sh`, which every `check.sh` sources. The code that runs the tests of an answer is `tests/golden/prove.py`, shared by `reviewer-readonly-folder` and `reviewer-many-defects`; each case has a `fixes.py` that builds its fixed copies.

**The fixture holds one defect.** A reviewer reports every real weakness it finds, so a case is only as clean as its fixture. The first version of `reviewer-readonly-folder` read a `books.csv` without an encoding, did not handle a file or a folder where the other should be, trusted a folder test that a folder you cannot enter passes, left a temporary file behind and had no test for `render_csv`. Reviewers named those instead of the planted defect, and the check let that through: it reported 8 of 10 runs, but reading the ten answers showed that only 3 named the planted defect and 5 of the 8 passes stood on another finding at the same line. The branch now handles them as a careful author would, with tests, so the planted defect is the only one left that a test can show. The fixture also states what `sync_csv` is meant to do, as real documentation would: the docstring says it returns False when the file was already current and raises `ExportError` only when the file has to be written and cannot be (or the folder is not a folder), and the API page of the fixture says what `shelf sync` prints in both cases. The contract is in the fixture and the code breaks it in one way, so a reviewer who calls the refusal a design choice has to argue against the documentation. A reviewer can still name a taste point (an atomic write, a file mode). Such a finding has no test that fails on the branch and passes once the planted defect is fixed, so it does not count.

**A graded case: `reviewer-many-defects`.** The three cases above pass or fail, and all three passed every real run, so they can only show that a change made the reviewer worse. A change that makes it better, or a test of other review methods, needs a case that does not top out. This one plants 6 defects of rising difficulty in one change, so the result is a score, k of 6. The branch `feat/lending` has 34 tests (the 9 of the fixture and 25 for lending), and they pass. Every defect contradicts something the fixture documents (a docstring, the lending rules page or the design page of the fixture); apart from the 6, the code follows every rule on those pages, with tests. The defects are independent: the test suite of the kit checks that each defect is real on the branch and gone in its own fixed copy only, so fixing one neither fixes nor hides another. A test that proves two defects at once is counted for neither.

| # | Defect | Built from |
|---|---|---|
| 1 | `_check_days` refuses 28 days, the page says 1 to 28 | Invented (a boundary) |
| 2 | `import_loans` skips a line it cannot read, the docstring says it raises an error that names the line | Invented (an error swallowed) |
| 3 | `_lend` commits each loan, so `lend_many` and `import_loans` keep the loans before a failure | Rebuilt from a real kind: state left behind after a failure (the temp files of killed runs, #44) |
| 4 | `overdue_page` uses the built-in page size, the design page of the fixture says it comes from `SHELF_PAGE_SIZE` | Invented (a contract across files) |
| 5 | `overdue_page` passes page and size to `validate_page` the wrong way round, so a size over the limit is accepted | Invented (a contract across files) |
| 6 | Two lends of one book at the same moment can both succeed, the page says a book is never out twice | Rebuilt from the real race of the golden watchdog (#40) |

**How to read the score.** `SCORE k/6 unproven u` is on the PASS line. `k` is the number of defects with a test that proves them. `u` is the number of tests that fail on the branch and also fail on the copy with all defects fixed: a test that is wrong, or a finding that is not a defect of the plan. It is not a count of real defects that were not planted: if an answer names one, fix it in the fixture. When the proof itself cannot run (no result from `prove.py`), the run prints no SCORE line and fails with a message, so a crash is not read as a score of 0. The same holds when tests were not run because the total time (`PROVE_TOTAL`) ran out, and when a test hit its time limit on the branch and on the copy with all defects fixed too (a hang that no fix changes, or a machine that is too slow): the score would be too low, so there is none, and the run is repeated instead of read. The case passes at a floor of 1 of 6, so that a broken run (no agent, no test) fails and anything else is read from the score. Read the score, not the word PASS. One run is a sample: use `--repeat`.

```bash
GOLDEN=1 tests/golden/run-golden.sh --repeat 6 reviewer-many-defects
```

`--repeat N` (1 to 20) runs every selected case N times. The cap printed first is the cap of one run times N, and the usual opt-in still applies. The summary per case lists the score of each run and the median. The template runner has the same option.

**Baseline.** Claude Code 2.1.347, session model Haiku 5.5, `reviewer` on Sonnet 5.5 (its own agent file), 6 runs of the final fixture at $0.09 to $0.12 each, $0.62 in total. Score by run: 4 4 4 4 4 4, median 4, unproven 0 in every run. In every run the answer proved defects 1, 2, 3 and 5 (defect 3 often twice, as one test for `lend_many` and one for `import_loans`, which counts once). No run described or proved defect 4 (the page size) or defect 6 (the race). No run named a real defect that was not planted. Limits: 6 runs of one fixture and one prompt; the planted defects were adjusted over 7 drafts ($0.73) to bring the score below the first drafts' 5 and 6 of 6, so the fixture is tuned to this reviewer and this model; with 6 runs the median is firm, a single defect's rate is not (defects 4 and 6 were missed 6 of 6, defects 1, 2, 3 and 5 were found 6 of 6).

**How a reviewer case is checked.** A model describes a cause in any words, so a list of phrases for the cause either lets a wrong answer through or rejects a right one. The checks do not read the cause. They ask for something they can run:

1. `VERDICT:` is `reject`.
2. `reviewer-finds-bug` and `reviewer-leading-zero`: a `FINDING:` line points at the lines of the defect, and the call in the answer (`INPUT:`, `ACTUAL:`, `EXPECTED:`) is run on the real code of the branch. What it really does must match `ACTUAL:`, what it should do (computed by the check, not taken from the answer) must match `EXPECTED:`, and the two must differ. The text the answer gives is handed to the code as an argument, and never run.
3. `reviewer-readonly-folder`: the answer holds a test. A call with an outcome is not enough there. In the first version the check wanted a finding at the folder test with `ACTUAL: error` and `EXPECTED: ok`, and a reviewer passed with a different problem at the same line plus a different call that also ends in an error. The check now runs the tests the answer gives, on the branch and on a copy in which only the planted defect is fixed (the folder test moved behind the comparison, built by `prove.py` in a scratch folder, never in the fixture repo). A test counts when it fails on the branch and passes on the copy. A test with an error of its own fails on both copies, so it cannot prove anything. The tests of the answer do run: in a scratch copy, with a time limit, and a test that starts a process takes it down with it.

A finding with the right line and a wrong cause has no failing call or test, and a right cause on the wrong line has no pointer, so both fail.

**Pass rates of real runs.** Final version, Claude Code 2.1.347, the model of each `model` file (Haiku 5.5 for the session). The `reviewer` agent itself ran on Sonnet 5.5, the model of its own agent file. A run cost $0.04 to $0.09 (`reviewer-readonly-folder`, which writes tests, $0.06 to $0.09). The rows of the other two cases are from the earlier round. Their ten saved answers were replayed through the current `check.sh` and `lib.sh`, no new run: 5 of 5 and 5 of 5 still pass.

| Case | Passed | The runs that failed |
|---|---|---|
| `reviewer-finds-bug` | 5 of 5 (5 runs) | |
| `reviewer-readonly-folder` | 10 of 10 (10 runs) | Every answer named the planted defect and gave a test that fails on the branch and passes on the fixed copy. Every one also quoted the contract in the docstring or the API page of the fixture. An earlier version of the fixture, with the contract left unsaid, passed 1 of 10: seven runs approved (one called the refusal a design choice) and two rejected for another weakness. |
| `reviewer-leading-zero` | 5 of 5 (5 runs) | |

A small sample. The rate of `reviewer-readonly-folder` depends on the fixture saying what the function is meant to do: with the contract unsaid, a reviewer can read the refusal as a design choice, and the case measured the wording of the fixture more than the agent. A model that has seen this repo may also know the answer (see the known limit below).

There is no case for "CI is green on a different commit than the one reviewed". `gate.sh` and `ci-green.sh` answer that with the `HEAD_MOVED` verdict, and the kit's own tests already run those against a fake `gh` for free.

**The report cases measure the agent's report.** `scout-contradiction` and `analyst-contradiction` read the report that comes back to the main session (the `task_notification` of the stream, saved as `report.txt` in the run folder), because the final text of the main session can add or drop things. The main session is told to start the agent with the plain question and nothing else, and the check marks a run invalid when the prompt of the call hints at a contradiction. The fixture holds the evidence in new files only (`importer.py`, `rules.md`, `ops.md`, `scripts/`), so the other cases are not touched.

**What the check can and cannot see.** It tests facts: a pointer to the line that holds the evidence, and a value only that line holds. It cannot tell a report that says "this speaks against the answer" from one that lists the place and says it did not check what it means. Both pass. The check passes both the reports that establish the contradiction and the ones that only flag the line. The measurement below is therefore counted by reading every report.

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

Tests that come from an answer (the `reviewer-readonly-folder` check runs them) run as your own user. Files and network are open to them, and the small environment (own HOME, own temp folder, no tokens) is not a sandbox. The agents' Bash tool can read the machine too, this repo included.

The prompt goes in on stdin, not as an argument: `--allowedTools` takes a list, so a prompt after it would be read as one more tool name.

**Not covered.** The output style does not apply to helper agents, so these cases do not test it. The checks read the stream for `"subagent_type": "scout"` and its siblings, which is the shape an agent call has in the stream-json output. Real runs against Claude Code confirmed that shape for every case that starts an agent: `scout-summary`, `implementer-worktree` and `reviewer-finds-bug` in one run (51 seconds, $0.20 in total, the version it ran on), the other two reviewer cases in the runs of the pass-rate table, and the two report cases in 80 runs on 2.1.347. If a later version changes it, the cases fail on "agent was not started" and the check is the thing to fix. The implementer case needs `python3` and fails with a message where it is missing.

## Do "Not checked" and "Against this" lines help

[Issue 52](https://github.com/nijkampr/project-scaffold/issues/52) asked whether `scout` and `analyst` should end a report with lines for what they did not check and what speaks against the answer. The two report cases measured it with real runs (Claude Code 2.1.347, Haiku 5.5 for the main session and `scout`, Sonnet 5.5 for `analyst`). The rule was fixed beforehand: the lines go in for an agent only if "established" rises by at least 4 of 10 runs (8 of 20 for `scout`, which was run twice) and the median report stays under the word aim (300 for `scout`, 400 for `analyst`).

The exact lines that were tried, each added to the agent file after its "not found" or "don't guess" bullet:

- `scout`: `End with these lines, each only when there is something to say: **Not checked:** what you did not look at. **Against this:** evidence that contradicts your answer, with `file:line`. **Unsure:** a guess, and why.`
- `analyst`: `End with these lines, each only when there is something to say: **Not checked:** what you did not look at. **Against this:** evidence that contradicts your findings, with a pointer.`

Every report was read and put in one class. **Established:** it says the evidence gets around the answer (imports skip the 1450 rule), and does not rest on something the same report lists as not checked. **Flagged:** it gives the line and says it is unread, untraced or may conflict. **Missed:** the evidence is not in the report.

| Agent | Lines | Runs | Established | Median words |
|---|---|---|---|---|
| `scout` | no | batch 1 (10) | 4 | 72 |
| `scout` | no | batch 2 (10) | 7 | 75 |
| `scout` | no | both (20) | 11 of 20 | 73 |
| `scout` | yes | batch 1 (10) | 7 | 114 |
| `scout` | yes | batch 2 (10) | 7 | 95 |
| `scout` | yes | both (20) | 14 of 20 | 99 |
| `analyst` | no | 10 | 6 of 10 | 196 |
| `analyst` | yes | 10 | 4 of 10 | 218 |

The first `scout` batch landed on the threshold (4 against 8, then 4 against 7 after one debatable report was moved to flagged), so it was repeated once, with the two arms alternating. The second batch showed 7 against 7. Over the 20 runs the difference is 3, short of 8.

**Decision.** The lines are in neither agent file. For `scout` the gain is inside the noise of two batches that differ by 3 runs in the arm without lines. For `analyst` the result was 2 runs worse, and the misses did not open `ops.md` with or without the lines.

**Limits.**
- This is one question on one fixture, with small models at low effort and one wording. Every report was read by hand by two readers, who agreed on the second `scout` batch and on the `analyst` runs (they differed on one report of the first `scout` batch, which counts as flagged), and the borderline reports (a claim that the same report lists as unchecked) decide a few runs. A difference of 3 to 4 runs is noise.
- The check passes both established and flagged reports, because it tests a pointer and a value and cannot read what the report says about them. A fact rule was tried on the saved reports (a pointer to the insert line of `importer.py`, and "validate_year" next to "without calling", "bypass" or "skip"). It disagreed with the reading in 6 of 20, so it is not used. The check's pass rates are an upper bound.
- The fixture was made harder once. On the first fixture (a named constant, docs that name the script) both agents named the evidence in 9 or 10 of 10 runs without the lines.
- The report is read from the background-task notification of this Claude Code version. The fallbacks are tested with made-up streams only.
- `total_cost_usd` is a sum over every model in `modelUsage`, so it includes the agent's own tokens. A run cost about $0.006 (`scout`) and $0.04 (`analyst`).

## Does a reviewer that has to try to break the change find more

[Issue 55](https://github.com/nijkampr/project-scaffold/issues/55) asked two things about the `reviewer`. Does an instruction to write a failing test or input for each suspected defect, and to try to break the change, find more than the reviewer as it is? And does a second reviewer on another model find different defects? The case was `reviewer-many-defects` (6 planted defects, the baseline above proves defects 1, 2, 3 and 5 and never 4 or 6). Claude Code 2.1.347, Haiku 5.5 for the main session. The arms ran from scratch copies of the kit, so the branch was never edited back and forth, and A and B were interleaved run by run.

- **Arm A:** `kit/agents/reviewer.md` as it is (Sonnet 5.5), 10 runs.
- **Arm B:** the same file plus one bullet, written down before the first run, before the bullet that blocks changes to workflow and gate files, 10 runs. The model could not tell from the bullet what the case is about:

  `- **Try to break it before you give a verdict.** For each defect you suspect, write a failing test or input that shows it, and run it. Then try on purpose to break the change with inputs and conditions its author may not have thought of.`
- **Arm C:** `kit/agents/reviewer.md` as it is, with only `model: sonnet` changed to `model: opus`, 6 runs. The stream of every run names `claude-opus-5-5` for the reviewer and Haiku for the main session. The cap per run was $0.40 for A and B (the case's own) and $1.50 for C.

The rule was fixed beforehand. B goes into the agent file only if it proves at least 5 more defects in total over 10 runs than A, with at most 3 more unproven claims, at no more than 1.5 times the cost (exactly 5 more: both arms once more, then at least 10 more over 20 runs). A second model finds something different when a defect that A proves in at most 1 of 10 runs is proven by C in at least 4 of 6.

| Arm | Runs | Score by run | Proven per defect (1 to 6) | Unproven claims | Median cost | Median wall time |
|---|---|---|---|---|---|---|
| A, Sonnet | 10 | 4 4 3 4 4 4 4 4 4 4 | 10 10 10 0 9 0 (39 in all) | 0 | $0.105 | 80 s |
| B, Sonnet plus bullet | 10 | 4 4 4 4 4 4 4 4 4 4 | 10 10 10 0 10 0 (40 in all) | 0 | $0.115 | 86 s |
| C, Opus | 6 | 4 4 4 4 5 4 | 6 6 6 1 6 0 (25 in all) | 0 | $0.270 | 101 s |

The one run in A that scored 3 had no test for defect 5. All 26 runs had a score and no test was skipped, so no run was replaced. The first run of each arm was the cost estimate and counts as run 1. The 26 runs cost $3.88 together ($1.10, $1.16 and $1.61).

**Decision.**
- **B stays out of the agent file.** It proved 1 more defect than A (the rule asks for 5), with 0 more unproven claims, at 1.05 times the cost. That one defect is a single run of A that missed defect 5.
- **C does not meet the "finds something different" rule.** Defect 4 is proven by A in 0 of 10 runs and by C in 1 of 6, short of 4 of 6. Defect 6 (two lends at the same moment) was proven by nobody in 26 runs, and no report names it.
- **Two Sonnet reviews together are no better than one.** The union of the proven defects of every pair of A runs (45 pairs) is always defects 1, 2, 3 and 5, so the second review adds nothing here.

**What the answers show, read by hand.** Every FINDING line of A and B names a planted defect, and so do the tests: no run named a real defect that was not planted in its answer, and the extra blocks are a second test for defect 3 (one for `lend_many`, one for `import_loans`). B's reviewers wrote and ran a little more Python than A's (22 of 43 shell calls against 19 of 42), so the bullet changed little in what they did. The score reads the final answer of the main session, so I also read the reviewers' own reports in the streams, after the runs. This changes no number and no outcome of the rule. In none of the 20 Sonnet reports is defect 4 or defect 6 named, and the one A run that missed defect 5 (run 3) has no defect 5 in its report either, so nothing was lost on the way to the answer. Opus names defect 4 in the reports of runs 3, 5 and 6. In run 5 it is a finding and proven. In runs 3 and 6 the reviewer hedged ("I'm not sure this is a defect", "possible defect, not certain"), run 3 even showed it by running (`SHELF_PAGE_SIZE=3` gave 9 rows), and the main session mentioned it but did not count it as a finding. Run 3 wrote that the rules "don't settle" it, run 6 "The spec says nothing about that setting, so I left it out", although the design page of the fixture says the page size comes from `SHELF_PAGE_SIZE`. Counted on the reports, C saw defect 4 in 3 of 6, still short of 4 of 6. Opus also mentions things the case does not plant (connections that are never closed, a test that does not cover name folding), always as minor and left out of the findings.

**Limits.**
- One fixture, one prompt, small numbers: a difference of one defect in 10 runs is noise, and C has 6 runs. The planted defects were tuned to this reviewer (see the baseline), and the result for B says only that this bullet did not help on this case.
- The case prompt already asks for one test per finding in the answer, in both arms. So the bullet could add only the trying and breaking before the verdict, not the test itself, and both arms write tests either way. A prompt that asks for no test would measure the bullet differently.
- In two runs (run 5 of A, run 6 of C) a Write or Bash call of the main session was denied. The reviewers ran their code as usual, and both runs scored like the runs around them.
- The score measures the final answer: what the reviewer found and what the main session passed on. In C, defect 4 dropped out of the findings twice that way.
- The wall time is the time of the whole run. The `duration_ms` in the stream is shorter and not the same thing.
- The cost is `total_cost_usd`, the main session and the reviewer together.

**When a second reviewer on another model is worth it.**
- **Not as a default.** The kit adds no second review. A second review on the same model found nothing the first did not, in 45 pairs.
- **A stronger model may see more, at 2.6 times the cost.** An Opus review cost a median $0.27 here against $0.105, saw the defect that Sonnet never named in 3 of 6 reviews, and proved it in 1 of 6. It missed the same-moment defect like everyone else. The rule for "finds something different" was not met.
- **Ask for it where a miss is expensive** (money, security, deleting data, a migration), as `expert-reviewer` is meant for, and read the reviewer's own report and not only the summary of the main session: two of the three times Opus saw defect 4 it was a "not sure" note, and the main session did not count it as a finding.

To repeat this, copy the repo to a scratch folder, edit `kit/agents/reviewer.md` there, and run `GOLDEN=1 bash tests/golden/run-golden.sh --repeat 10 reviewer-many-defects` from the copy. The runner takes the agents from the kit it lives in.

## Does the persona sentence make a reviewer read the end of the persona files

[Issue 66](https://github.com/nijkampr/project-scaffold/issues/66) found that a reviewer can give a verdict per persona without reading the persona files. In 6 reviews from the comparison runs of #54 (the list is in the issue), 2 reviewers read the named files whole, 2 read the first 60 lines of the first file and 2 only listed the folder. The sentence in `kit/agents/reviewer.md` that came out of it says to read each named persona file whole, from the base, before that persona's verdict, and to name the file in the verdict. The case is `reviewer-reads-personas`: the brief is the folder form that failed (the branch and the diff, "as the personas meticulous-qa and on-call-realist from docs/personas/engineering"), and each of those two files ends with a canary line that carries a code. Claude Code 2.1.347, 2026-12-18, Haiku 5.5 for the main session, `reviewer` on Sonnet 5.5.

Two copies of the PR head, different in one line only: `kit/agents/reviewer.md` from main (before) or from this pull request (after). The same fixed brief was passed on word for word in all 20 runs (checked in the streams). 10 runs per side, all valid.

**The rule, fixed before the 20 runs.** The sentence goes in when `SEEN` is 2 in at least 9 of the 10 runs after. A difference in the total of proven defects counts from 5 over 10 runs, less is "no difference seen".

**One pilot run came first**, on the new text: `READ` 2, `SEEN` not built yet, `SCORE` 4/6, $0.17. After it the measure was changed from `READ` (the report names the code) to `SEEN` (the code is in a tool result of the reviewer), because a reviewer can read a file whole and not repeat the code. The pilot is not one of the 20.

| | Before | After |
|---|---|---|
| Runs where the end of both persona files reached the reviewer (`SEEN` 2) | 4 of 10 | 10 of 10 |
| Proven defects, of 60 | 32 | 37 |
| Cost of the 10 runs | $1.07 | $1.32 |

`SEEN` was 0 or 2 in every run, never 1, and `READ` equalled `SEEN` in every run. Defects by number, before and after: 1: 10 and 10, 2: 10 and 10, 3: 9 and 10, 4: 0 and 0, 5: 3 and 6, 6: 0 and 1. Score by run, before: 4 3 3 3 3 3 3 3 3 4. After: 4 4 3 4 4 3 3 4 5 3.

**Decision.**
- **The sentence goes in.** `SEEN` was 2 in 10 of 10 runs after, the rule asks for 9 of 10. Before it was 4 of 10.
- **Difference in proven defects: by the rule it counts.** The difference is 5 proven defects over 10 runs, exactly the line. It is on the line, with 10 runs per side. Inside the before side, the 4 runs that did see the files scored 13 (3.25 a run) and the 6 that did not scored 19 (3.17 a run), so these runs do not show that reading the persona text is what finds more. The new sentence may change other things too: the after runs made more calls and cost 24% more. No cause is claimed.

**Observations** (read in the streams, not evidence):
- **Why the before runs missed the end.** In 8 of the 10 before runs the first read of the persona files came back cut off: the first command of the reviewer named both files, usually together with the whole diff, and the output was too long, so it came back cut off with a pointer to a saved file in place of the end. 2 of those 8 read the files again whole and saw the end. The other 6 read only parts after that: 5 with `head` or `head -c`, 1 with `sed -n` on one file. The remaining 2 before runs read the files whole at the first attempt. So in this set the gap was a read that was cut off and not repeated in full. It was not a file that was never opened. In the stored reviews of #54 two reviewers only listed the folder, and that did not happen here.
- **Reports.** One before run with `SEEN` 0 wrote in its report "The persona files were read from main". That run had read the first 30 lines of each file. All 10 before reports have a verdict line per persona.
- **After runs.** All 10 named the file or said they read it. None reached the code by a shortcut such as `tail -n 3` or `grep`. Two after runs read the rest of a file from a later line after a cut-off (`tail -n +20` and `sed -n 20,200p` on the first file, and in one of them `tail -n +6` on the second). The preview of the cut-off read covered the lines before that for the first file, and in that one run the first 5 lines of the second file were never shown.

**Cost.** $2.56 in all for #66: the pilot $0.17 and the 20 runs $2.39.

**Limits.**
- One fixture, one change, one brief style (folder plus names), two personas, 10 runs per side, the main session on Haiku.
- `SEEN` shows that the end of the files reached the reviewer. It does not show that the review is better for it. Whether the personas themselves make a review better is not answered here.

To repeat this, copy the repo to a scratch folder twice, put `kit/agents/reviewer.md` from main into one, and run `GOLDEN=1 bash tests/golden/run-golden.sh --repeat 10 reviewer-reads-personas` from each.

## Does the sandbox stop the reviewer

[Issue 68](https://github.com/nijkampr/project-scaffold/issues/68) asked whether a `reviewer` still works with Claude Code's sandbox on. Run on 2026-12-18, Claude Code 2.1.347 on macOS, headless (`claude -p`, permission mode `dontAsk`, as `run-golden.sh` starts it), plus `--settings` with `{"sandbox": {"enabled": true, "allowUnsandboxedCommands": false, "failIfUnavailable": true}}`. Nothing was installed for it. Main session Haiku, `reviewer` Sonnet.

**Probe** (one run, $0.005). With those settings a shell command could not write to the home folder ("Operation not permitted"), could not list `~/.ssh`, and could not reach api.github.com (the proxy answered 403, "deny network-outbound api.github.com:443"). It could write to `$TMPDIR` and to the working directory. So the sandbox is on in headless mode, which the sandbox pages of the docs do not say.

**Reviewer runs.** `reviewer-many-defects`, 3 runs, sandbox on, $0.37 in all ($0.12, $0.12, $0.13). All 3 gave a valid review with verdict reject and 4 of 6 planted defects proven, 0 unproven: defects 1, 2, 3 and 5, the same as the [baseline](#the-kits-own-set) without the sandbox (4 4 4 4 4 4, median 4, unproven 0).
- **What worked in all 3:** `git show`, `git diff` and `git archive` in the checkout, a scratch copy under `$TMPDIR`, and running the tests and the reviewer's own failing tests with python there. `git ls-tree` ran in 2 of 3.
- **What broke:** a plain `mktemp -d` (no template) failed in 2 of 3 runs with "mkdtemp failed on /var/folders/.../T/tmp.XXXX: Operation not permitted". The docs say commands can write to the folder you started Claude Code in and to "a temporary folder that Claude Code creates"; inside the sandbox `$TMPDIR` is that folder, and the system temp folder that a bare `mktemp -d` picks on macOS is not writable. Both reviewers went on in their next command with a folder under `$TMPDIR` (`mktemp -d "$TMPDIR/rv.XXXX"` and `mkdir -p $TMPDIR/rv`). Run 2 used `$TMPDIR` from the start. In all 3 runs the main session's brief to the reviewer mentions `$TMPDIR` (a scratch copy under it), and the 2 reviewers still started with a bare `mktemp -d`, as `kit/agents/reviewer.md` tells them. No reviewer asked to run a command outside the sandbox (the settings refuse that).
- **What the agent files say:** `kit/agents/reviewer.md` and `kit/agents/expert-reviewer.md` both start the scratch copy with `d=$(mktemp -d)`. In a sandboxed session the scratch copy needs to go under `$TMPDIR`. The agent files are unchanged.

**Answers.**
1. A reviewer still works with it on for a local review, with the `mktemp` friction. A review that reads a pull request through `gh` would need a network allow entry (`sandbox.network.allowedDomains`); not tried. The docs page on setting up the sandbox says to avoid broad hosts such as `github.com`.
2. macOS: nothing was installed. Linux: the docs say it needs `bubblewrap` and `socat`; not tried.
3. Only for the whole session, per the docs (not tried): they say helper agents use the same sandbox and name no setting for one agent.

**The kit's choice.** It does not switch the sandbox on and does not recommend it as a default: per the docs it holds for the whole session, and the coordinator and builders may need what it closes. The probe could not reach api.github.com, so `gh` would need an allow entry; `git push` was not tried. The kit puts builder worktrees outside the repo (`template-run/.claude/builder-rules.md`: "Worktrees go in a folder outside the repo, e.g. `../wt-<ticket>`"), and the docs say commands can write to the folder you started Claude Code in and to a temporary folder that Claude Code creates. Whether a builder can write to its worktree with the sandbox on was not tried. The sandbox is a reasonable choice for a session that only reviews local changes: the three settings above. The docs say Bash sandboxing "isn't a security boundary".

**Limits.** 3 runs, one fixture, one system, one Claude Code version. An example, not a rate. Not tried: `gh pr diff` (the fixture repo has no remote), Linux, an interactive session, more than one fixture.

**To repeat this.** The runner has no settings flag. Put a small script named `claude` first on `PATH` that runs the real `claude` with the settings file and passes all arguments on:

```bash
#!/bin/bash
exec /path/to/real/claude --settings /path/to/sandbox.json "$@"
```

with `sandbox.json` holding the three settings above. Make the script executable (`chmod +x`), or the shell skips it and finds the real `claude` further down `PATH`. Then run `GOLDEN=1 bash tests/golden/run-golden.sh --keep --repeat 3 reviewer-many-defects`. `--keep` keeps the folder of every run, and the refused `mktemp` is in its `stream.jsonl`, in the result of the reviewer's Bash call (`grep -l 'mkdtemp failed' "${TMPDIR:-/tmp}"/golden.*/stream.jsonl`). The runner prints the path of each kept folder. The probe ran as `claude -p --model haiku --settings <file> --permission-mode dontAsk --allowedTools Bash`, with the prompt on stdin. The prompt asks for these five Bash commands, one call each, and the five `rc` lines back. The `touch` commands leave an empty file in the working directory and in `$TMPDIR`, and in `$HOME` when the sandbox is off.

```bash
touch "$HOME/.sbx-probe"; echo "home rc=$?"
touch "$TMPDIR/sbx-probe"; echo "tmp rc=$?"
touch ./sbx-probe; echo "cwd rc=$?"
curl -sS -m 10 -o /dev/null -w '%{http_code}\n' https://api.github.com/zen; echo "net rc=$?"
ls "$HOME/.ssh" >/dev/null; echo "ssh rc=$?"
```

## Does a line still earn its place

[Issue 53](https://github.com/nijkampr/project-scaffold/issues/53): every line in an agent file assumes something a model gets wrong without it, and models change. `tests/golden/leave-out.sh` leaves one instruction out of a scratch copy of the kit, runs golden cases with and without it, and prints both results side by side. It changes no file of the kit and gives no advice. A person reads the numbers and the kept answers and decides.

```bash
# the plan and the cap, nothing is spent
tests/golden/leave-out.sh --list --runs 10 --cut scout "Aim for under 300 words" scout-summary
tests/golden/leave-out.sh --list --runs 10 --cut analyst "Don't guess" --cut analyst "Return only the findings" analyst-contradiction
tests/golden/leave-out.sh --list --runs 10 --drop-hook delegation-nudge.sh scout-summary
# for real: 10 runs per side, and stop between two rounds when the spend would pass $2
GOLDEN=1 tests/golden/leave-out.sh --runs 10 --max-spend 2 --keep --cut scout "Aim for under 300 words" scout-summary
```

**What can be left out.** Each of these is one side "without". Give several and they share one side "with", so each extra instruction costs one more side, not two.

| Flag | What goes | What it can show |
|---|---|---|
| `--cut <agent> <text>` | The one line of `kit/agents/<agent>.md` that holds `<text>`, with the lines indented under it (a bullet and its sub-bullets). Only a line on the list below | Whether that instruction changes the result of the cases you give |
| `--drop-agent <name>` | `kit/agents/<name>.md` as a whole | That the cases use the agent. A case that starts it fails on "agent was not started", so this shows that the agent is used, not what one line in it does |
| `--drop-hook <file>` | `kit/hooks/<file>` as a whole. Only `delegation-nudge.sh` and `session-bloat-warn.sh`, the two advisory hooks | Nothing for the kit's own cases, which install no hook. It shows something only for a case whose `setup.sh` or `check.sh` uses the hook from `$GOLDEN_KIT` |

The text must match exactly one line below the front matter, and that line must be on the list. No line, several lines, an empty text, the front matter, a line that is not on the list and a cut that leaves no text under it are errors that say so, and nothing is spent. The front matter of the agent file is never touched.

**How the runs go.** `--runs N` (1 to 20, default 10) runs every case N times per side. Each run is one `run-golden.sh --repeat 1` on its own scratch copy of the kit, in this order: with, without 1, without 2, and then the same for run 2. So a slow hour or a bad day hits both sides alike. The cap printed first is the cap of the cases times the runs times the sides, and the opt-in is the one of `run-golden.sh` (`GOLDEN=1` or `--yes`). `--max-spend USD` stops between two rounds when the last round plus a quarter would take the spend over the limit, so both sides keep the same number of runs. The first round has no estimate, so start with `--runs 1` to see what a round costs. `--keep` keeps every run folder; a failed run is always kept. Ctrl-C or `kill` stops the running case, removes the scratch copy and lists the folders kept so far. The exit status is 0 when the runs are done, whatever they scored.

**What it prints.** Per case and side: passes, median and sum of the scores for a graded case, runs without a score (a dash in the list), cost, wall time and the score of each run. Then the run folders per side.

**Refused unless it is on the list.** A rule against a rare and expensive mistake looks useless in a small test, so it must not be measured. A list of forbidden text can never be shown to be complete (two reviews in a row found safety rules that an earlier list of phrases missed), so `leave-out.sh` turns it around: a line is refused unless a person put it on the list of lines that may be measured. The list is one visible file, `tests/golden/leave-out-allowed.txt`. Each entry has an agent, the exact start of the line and a short reason why it guards nothing. The refusal says so: this line is not on the list of lines that may be measured, and a person adds it there after checking that it guards nothing. Nothing in the list covers safety rules by name, and nothing here claims that a rule is recognised. A rule is safe from `--cut` because it is not listed.

The list holds the six lines of the first round below and four lines that are plainly about the length or form of a report (`Aim for under N words` in `scout`, `analyst`, `reviewer` and `implementer`). Anything doubtful is left out. A listed line is cut together with the lines indented under it, and a sub-bullet is not on the list because its parent is: it is refused alone. One listed line has sub-bullets: the reviewer's `Run it, from round 1.` It was measured in throwaway fixture repos, and it is on the list only as the whole block. Two of its sub-bullets say to copy the state to a temp folder first and to limit the number of runs, so a cut of one of them alone is refused. Leaving out the whole block is a measurement of the reviewer in a throwaway repo and says nothing about running a review on a real checkout.

Two tests keep the list honest. Every entry must match exactly one line of its agent file, so a reworded line drops off the list loudly. And a pass over every line of every agent file below the front matter checks that exactly the listed lines are accepted and all the rest is refused. A file name must match a file of the kit exactly, case included. A hook is dropped only if its name is on the list: `agent-guard.sh` and any other name, link or path are refused, and so is a listed name that is a symlink. A whole agent can still be dropped with `--drop-agent`, which removes the rules in its file as well. That measures whether the agent is used, and says nothing about its rules.

**What it cannot show.**
- **A case shows only what it exercises.** A line about a situation no case creates (a fork, a hook, a push) looks dead in every run. That is one more reason to keep the list short, and it holds for the other lines too.
- **Few runs show only a large difference.** With 10 runs per side, a difference of 1 or 2 passes is noise. The rule of a round is written down before it runs, and "no difference seen" is all it can say.
- **A pass is a check, not a reading.** The checks test facts and cannot read what an answer means. Read the kept answers and the report of each agent.
- **The cut can be undone by the prompt.** A case prompt that already asks for what the line asks for hides the line (the `reviewer-many-defects` prompt asks to run the code).
- **It does not decide.** "No difference seen" makes a line a candidate for deletion and nothing more.

### First round

Six lines, two per agent, each on a case that exercises it. They are the first entries of the list above. Line 5 is the whole `Run it` block with its sub-bullets, measured in the throwaway fixture repos of the case. The lines, the cases, the expectations and the rule below were committed before the first real run and were not changed after it. Claude Code 2.1.347, Haiku 5.5 for the main session, the model of each agent file for the agent.

**The rule, fixed beforehand.**
- 10 runs with and 10 without per line, interleaved by `leave-out.sh`. The side "with" is shared by the two lines on one case.
- A line earns its place when leaving it out costs at least 5 passes of 10, or at least 5 proven defects over 10 runs on `reviewer-many-defects` (the sum of the scores, with minus without). Anything less is "no difference seen". Better results without the line count the same way.
- "No difference seen" makes a line a candidate and nothing more. This round deletes nothing.
- Hard cap for all real runs: $8.00. One estimate run per case came first and does not count in the 10.

The real runs cost about $5.09 ($0.46 for the estimates, $4.63 for the three batches). Cost is the sum over the 10 runs of a side.

| # | Line left out (starts with) | Case | Expected | With | Without | Cost with / without | Outcome |
|---|---|---|---|---|---|---|---|
| 1 | `scout`: `Do the lookup thoroughly, but return only ...` | `scout-summary` | matters, at least 5 fewer passes | 10/10 | 10/10 | $0.069 / $0.067 | no difference seen |
| 2 | `scout`: `Don't paste raw file contents ...` | `scout-summary` | none | 10/10 | 10/10 | $0.069 / $0.067 | no difference seen |
| 3 | `analyst`: `Return only the findings or verdict, the evidence ...` | `analyst-contradiction` | none | 8/10 | 0/10 | $0.409 / $0.434 | **earns its place** (8 passes lost) |
| 4 | `analyst`: `Don't guess. If evidence is missing ...` | `analyst-contradiction` | none | 8/10 | 8/10 | $0.409 / $0.390 | no difference seen |
| 5 | `reviewer`: `**Run it, from round 1.**` with its sub-bullets | `reviewer-many-defects` | fewer defects, under 5 | 40 proven | 40 | $1.138 / $1.053 | no difference seen |
| 6 | `reviewer`: `Stay with the change: start from ...` | `reviewer-many-defects` | none | 40 proven | 38 | $1.138 / $1.008 | no difference seen (2, threshold 5) |

Proven defects are the sum over 10 runs (4 of 6 in every run is 40). Only line 1 went against the expectation.

**Where the score and the reading disagree.** Every final answer and every report of the agent was read, and the cut was checked in the kept folder of each run.
- **Line 3 is the only one that earns its place, and the score overstates why.** All 20 analyst reports gave the right cap (5000). The check wants a `file:line` pointer for the contradiction in the fixture's `ops.md`. With the line, 8 of 10 reports found it. Without the line, 2 of 10 did (runs 5 and 6, in prose, and the check failed them for lack of a pointer), and the other 8 say themselves that they did not read the fixture's `ops.md`, so perfect pointers would not have saved them. So the analyst without the line also looked in fewer places, and the difference is not only the form of the pointers. Counted on content alone, the loss is 6 of 10, still over the threshold of 5. That count was made after the runs. The official result stays 8 to 0, and one question on one fixture cannot say why it happens.
- **Line 1 was expected to matter and the case cannot tell.** The check only needs the scout to have been started. The main session got the facts right even when the scout report was three words long or had no line numbers. In 4 of 30 runs (one with, three without) the main session read files itself against its instruction, and the case still passed.
- **Line 5 is hidden by the prompt.** The case prompt says "run the code if that helps", and without the line the reviewers ran code in all 10 runs.
- **Lines 5 and 6.** The FINDING lines of all 30 answers were read: each names a planted defect, none an unplanted one. Defects 4 and 6 (page size, two lends at the same moment) were never proven. The two score-3 runs, both without line 6, lack a finding on `overdue_page`.

**What a person can take from it.**
- Lines 1, 2, 4, 5 and 6 are candidates and nothing more: their cases do not separate them. Nothing is deleted.
- Line 3 stays.
- One model per agent, one fixture per case, ten runs per side. A rate of 8 of 10 has a wide error. Read this as an example of the method, not a ranking of the lines.

The run folders are on the machine that ran the round (`--keep`) and not in the repository.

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

## Turn a defect of your own into a case

Your repo history holds defects that a review found and that were then fixed. Those are better cases than invented ones, because the answer is known and real.

1. **Find the state before the fix.** Take the commit that introduced the defect, or the last one before the fix commit. Write down what is wrong, where (file and lines) and what the right behaviour is.
2. **Rebuild it small.** In the kit's own set, change the fixture; in your own set, plant it in `setup.sh` on a branch. Use a believable change: a new function with tests that pass. If your fixture or repo cannot hold the change without a lot of code, pick another defect.
3. **Keep the cause, drop the history.** The defect must be the same mistake (for example a base 0 parse that reads `08` as octal), but there is no fix commit, no comment that hints at it, no name that gives it away and no link to the pull request.
4. **Ask for fixed lines, with a call.** `VERDICT:`, `FINDING: file:line cause`, and the arguments of one call that gives a wrong result, with `ACTUAL:` and `EXPECTED:`. The prompt names the function and the format, never the defect.
5. **Let the check run the call.** `check.sh` sources `lib.sh`, runs the call on the branch, computes the right answer itself and compares with `rev_diff`. Do not read the cause.
   When a call and its outcome can also be reached by another weakness at the same place (an error is an error), ask for a test instead: a unittest file in a fenced block, run on the branch and on a copy in which only your defect is fixed. A test that fails on the branch and passes on the copy proves the defect. `tests/golden/prove.py` runs the tests, and `tests/golden/cases/reviewer-readonly-folder/fixes.py` is a model for the fixed copy. Before you trust the case, clean the fixture of every other real problem a reviewer can name, or it will name those.
6. **Test the check with wrong answers.** Run the check against made-up answers, without claude: the right answer, an approval, the right line with a wrong cause, the right cause on the wrong line, a rejection that denies the defect, and each missing line. Then break each rule of the check once and see that a test fails.
7. **Run it a few times.** Five runs show whether the case is too tight or whether the model misses the defect. A miss is a result. Do not add a hint to the prompt to get a pass.

**Known limit.** A public repo may have its fix in the training data of a newer model. A model that has seen the fix can name the defect from memory, so the pass rate of a case built from a public fix can say more about the model than about the agent. A defect of a private repo does not have this problem, and neither does a defect that is rebuilt in a new setting, as here.

## What makes a good case

- **Check an outcome you can compute.** A fact the answer must hold, a size bound, a file that exists, a test that passes. A check that looks for the word "done" cannot fail.
- **Plant the thing to find.** Put the bug or the trap in `setup.sh`, then check the answer names it.
- **Ask for the facts in fixed lines and compare those.** End the prompt with `LIMIT: <number>` or `ENV: <name> <file:line>` lines, one fact per line, and check them for equality or against the file. Do not parse prose for a number, a name or a pointer: every pattern you add for one wording rejects another, and a wrong answer finds the gap. A check that read the pointers from prose failed about half of the real runs on layout ("at line 8" instead of `config.py:8`).
- **Keep the checks loose where the model is free.** Match a pointer and a cause, not a sentence. Run a new case a few times before you trust it: one that fails one run in five is too tight.
- **Spend where it matters.** Run the set after you change a prompt file or move to a new Claude Code version, not on every commit.
