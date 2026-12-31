# Contributing

How to change the kit itself. If you only want to use it, start at the [README](README.md).

The rules for agents working on this repo are in [AGENTS.md](AGENTS.md).

Every change goes through a pull request. Put the docs it affects and a line in [CHANGELOG.md](CHANGELOG.md) in the same pull request (one line, the subject of the squash commit on main, as `git log --first-parent --format=%s main` prints it), and write the tests before the code. Do not add a sign-off line from a tool to commit messages or pull request descriptions.

## Run the tests

You need bash, git and jq, and for the figure and SVG checks python3 and ruby. Those checks say so and skip when a tool is missing. The parts `vs`, `chain`, `long`, `tickets` and `spoils` need python3 as well, and `tickets` and `spoils` also need the `sqlite3` command line: cases are repaired and walked through with it. It comes with macOS; on Debian and Ubuntu it is the package `sqlite3`.

```bash
bash tests/run-tests.sh      # scripts, hooks, status line, against a fake gh. No network.
bash tests/check-docs.sh     # the docs: links, anchors, counts, dashes, banned words
bash tests/run-linux.sh      # the suite in Ubuntu 22.04 (jq 1.6) and 24.04 (jq 1.7).
                             # Needs podman or docker. --rebuild builds the images again
                             # (an image is reused once it exists).
```

The first two print one line per problem and exit 1, or print a summary and exit 0. Give a run a time limit when you run it from a script: `timeout 5400 bash tests/run-tests.sh`. A full run has taken 40 to 60 minutes on a Mac laptop that was also doing other work, so a shorter limit can cut it off. Stock macOS has no `timeout`: install coreutils (`brew install coreutils`, the command is then `gtimeout`) or use the `perl` one-liner in `kit/agents/reviewer.md`. A run uses a temporary home folder and never touches your `~/.claude`, and every gate run in the suite has a time limit, so a broken script fails a case instead of hanging it.

`run-tests.sh` is cut into seven parts, and `bash tests/run-tests.sh core` (or `vs`, `incident`, `chain`, `long`, `tickets` or `spoils`) runs one of them: `core` is the kit itself, `vs` the comparison of the kit against plain Claude Code, `incident` the worlds and judges of incidents `b`, `c` and `d` of the investigation task and of the build task, incident `e`, `chain` the comparison over a chain of tickets, `long` the runner of the long session task in `tests/vs/long/` against a fake claude, `tickets` that task on its real tickets (`test_long.py` and the runner's run on them), `spoils` the hidden tests of its cases against their spoiled copies. Without an argument every part runs. Each part also runs the checks of its own stderr at the end, so the case counts of the seven parts add up to the count of a full run plus six times the number of those checks. A new stage goes between the `if part <name>` and `fi # part <name>` lines of one part; `tests/lint-parts.sh` fails when a stage is in none, or when the workflow leaves a part out. The `core` part runs it, and so does the `ci-ok` job, outside the matrix.

**How the tests are written.** An assertion that has several parts is one case: use the `upx` helper for a chain of conditions and `each` when a pattern has to match in every file. `bash tests/lint-chains.sh tests/run-tests.sh` fails when a case helper is followed by `&&`, `||` or `;`, because the rest of the chain would run uncounted. It also fails when a function name is defined twice: the second definition replaces the first for every later case, and a run of one part cannot see that. Only the same one-line definition may be written again. For a new guard or rule, prove the test: remove the guard in a scratch copy and check that a case fails. Several rules in the docs are pinned by a case that greps for the sentence. When you move or reword such a sentence, keep the rule and update the case.

## Docs rules that fail the check

Three rules look picky. Here is why they exist.

- **Line 5 of every page in `docs/` is the navigation line**, `Back to the [README](../README.md). Next: [title](page.md).`, and the next page follows the order of the Documentation table in the README. A reader who gets to a page from a search finds the same two links in the same place on every page, and the last page has no Next. Add a page: put it in the README table, and the page before it gets the new Next.
- **Link text for a docs page is the page title in lower case** (`[run kit](run-kit.md)`, `[daily use](daily-use.md)`), and a link with an anchor never uses the file name as its text. The docs had the same page linked as `reference.md`, `reference` and `Reference`, which reads as three different places.
- **Maintainer words stay in this file.** The README and `docs/` pages must not mention `tests/run-tests.sh`, `tests/check-docs.sh`, `tests/run-linux.sh`, `tests/lint-chains.sh`, `make-figures` or `ci-logic`. A user of the kit does not have those files in their own repo, and a command that cannot run there is a trap. Put such text here.

The same check also keeps one vocabulary (progress log, agent and status line, not `ledger`, `subagent` or `statusline`), a glossary link on every page that uses a term with a glossary entry, and the count of files that `install.sh` copies. The message names the rule; the header of `tests/check-docs.sh` lists them all.

## The figures

Every figure in the docs is drawn by `docs/assets/make-figures.py`. The ones that show output run the kit's own scripts on fixed input and are real output: the status line, the install and update captures, the gate verdicts and the session warnings. They run in a throwaway home folder and repo, with a fake `gh`, a fixed clock, and paths and the kit commit replaced by fixed values. The diagrams are laid out by hand in the script, so to change one you edit the script. The file badges in the install figure and its footer claims are read from real `new-project.sh` runs, and the script stops if the kit stops matching them. Every figure is static: it shows all of its content without CSS, animation or script, so it reads the same in a browser, in a preview and with reduced motion. The persona diagram lives in `kit/personas/process.svg` because `new-project.sh --personas` copies that folder.

```bash
python3 docs/assets/make-figures.py          # rewrite the figures
python3 docs/assets/make-figures.py --check  # fail when a figure is out of date
```

Commit the figures it rewrites. `tests/check-docs.sh` runs the script with `--check`, and it also fails on a figure that is not static or not self-contained (a style block, script, animation, opacity 0, hidden text, an outside resource, an event handler), on a figure no page uses (a mention in an HTML comment does not count), on an image without alt text, on a Mermaid block and on an image that points at a missing file. The alt text of an image is the `desc` of its figure.

## Continuous integration

`.github/workflows/test.yml` runs the tests on ubuntu-22.04 (jq 1.6), ubuntu-latest (jq 1.7) and macOS (bash 3.2).

The suite runs in its parts side by side, one job per system and part, named like `test (ubuntu-latest, vs)`. The other steps (syntax, docs, install and the rest) run once per system, in the `core` job. A new part goes into `PARTS` in `tests/run-tests.sh`, which is the one list: the workflow builds its jobs from it and needs no edit. In the first run with parts, `core` took 16 minutes on macOS, and the parts that finished on Ubuntu took 9 to 13. The long session tests later needed more than the 50 minutes of a job on macOS as one part and became `long` and `tickets`. When one part grows much longer than the others, move a stage or add a part. Keep the number of parts small: few macOS jobs can run at once on a free account, and a run on `main` starts one per part. A job that never got a runner shows as cancelled after about 15 minutes with no step started. That is not a test failure: run the failed jobs again. `ci-ok` is red all the same.

| Event | Ubuntu (both) | macOS |
|---|---|---|
| Push to main | Every part | Every part |
| Pull request that changes anything except `LICENSE` | Every part | `core` only |
| Pull request that changes only `LICENSE` | Every part | Nothing |
| Run started by hand | Every part | Every part |

**What a green pull request proves:** every part passes on both Ubuntu systems, and `core` with the once-per-system steps passes on macOS. A pull request that changes only `LICENSE` runs nothing on macOS, so it proves nothing there. **What it does not prove:** that any other part passes on macOS. A break that only macOS shows in one of those parts turns up on `main`, after the merge. So watch the run on `main` after a merge, and fix a red `main` at once. macOS jobs are limited this way because hosted macOS runners queue for a long time and get cancelled, which held pull requests up for hours.

**The full run by hand**, for macOS proof of a part before a merge: `gh workflow run test.yml --ref <branch>`, or "Run workflow" on the workflow's page under Actions. It takes no inputs and works for a branch of this repo that has this workflow, not for the branch of a fork. It runs the head of the branch, while a pull request run tests the merge with the base branch, so merge `main` into the branch first if that matters. Its last job is named `ci-ok-manual`, not `ci-ok`. **The gate does not wait for the run by hand and does not read its result:** with `CI_CHECK=ci-ok`, `gate.sh` reads only the `ci-ok` of the pull request run. Whoever wants the macOS proof waits for the run by hand to finish and reads its result (on the Actions page, or `gh run watch <run id>`) before running the gate.

The rule is cautious: **a path that a test reads or runs needs macOS, and a path that nobody has looked at needs it too.** The tests read the docs, the README, `CHANGELOG.md`, `CONTRIBUTING.md`, `VERSION`, `template/`, `template-docs/` and `template-golden/` (`tests/check-docs.sh`, the figure check, the new-project cases and `check-adrs.sh` run from them), so a docs-only pull request runs `core` on macOS as well. Only `LICENSE` leaves it out: a test copies it into a fixture, but none looks at its content. A renamed file counts under its old and its new path, and a control character (a newline, a tab) in a changed file name runs macOS. On a private repo macOS minutes are billed at ten times the Linux rate, so a path may leave macOS out only when `grep` shows that no file in `tests/` looks at its content. The rule, with the choice per path next to it, lives in `.github/ci-logic.sh`.

**A new push to a pull request cancels the run of the commit it replaces** (a `concurrency` group per pull request). A run on `main` that has started is not cancelled. One that still waits for its turn is replaced by a newer push to `main`, whose run holds both commits. A run by hand has a group of its own, so it never replaces a push run. The cancelled `ci-ok` of a superseded commit shows as failed, and the run of the newest commit is the one that counts.

**`ci-ok` is the one check to require.** It needs the `changes` job and every `test` job of the run, fails when any of them failed, was cancelled or was skipped, and passes when macOS jobs were left out on purpose. A job that was never started does not show in those results, so `ci-ok` works out the jobs of the event again (`.github/ci-logic.sh`) and fails when the `test` job was given any other set. A job that does not run is invisible to `gate.sh` without `CI_CHECK`, so with branch protection or the gate on this repo use `ci-ok`, for example `CI_CHECK=ci-ok`.

**A pull request can change its own CI.** On a `pull_request` event the workflow file comes from the pull request, and the `changes` and `ci-ok` jobs run that pull request's copy of `ci-logic.sh`. A base copy of the script alone would protect little, since the workflow that calls it is the PR's too, so the jobs are left as they are. The guard is a person or a reviewer: **a change under `.github/` gets a look before the merge**, and the gate cannot see it. CODEOWNERS on `.github/` with a required code-owner review makes it a rule.

## Where things are

```text
install.sh             once per machine (--update, --check, --uninstall)
new-project.sh         per repo: [--dry-run] [--run] [--docs | --no-docs]
                       [--personas] [--golden] <repo>
AGENTS.md, CLAUDE.md   the rules for an agent working on this repo (CLAUDE.md only imports AGENTS.md; the install scripts copy neither)
VERSION                the kit version, one line
kit/                   agents, skills, hooks, output-styles, lib (status line), settings.example.json:
                       install.sh copies these to ~/.claude
                       personas/: install.sh installs it, new-project.sh --personas copies it into a repo
template/              CLAUDE.md and PROGRESS.md, added by the default size,
                       --docs and --run
template-docs/         docs/adr/, docs/brief-template.md and .claude/check-adrs.sh (--docs)
template-golden/       .claude/golden/: README.md, run.sh and one example case (--golden)
template-run/          .claude/handoff.md, builder-rules.md, ci-green.sh, gate.sh,
                       gate.conf, pr-text-check.sh (--run)
docs/                  the documentation pages, and docs/assets/ with the figures
                       and their generator
tests/                 run-tests.sh, check-docs.sh, lint-chains.sh,
                       lint-parts.sh, run-linux.sh
tests/golden/          the kit's own golden cases: run-golden.sh, leave-out.sh (one instruction left out, both sides run), fixture/, cases/ (spends real tokens, never run in CI)
tests/vs/              the kit against plain Claude Code: run-vs.sh (spends real tokens, never run in CI), tasks/, tasks-hard/ (candidates for a harder second set, with PROMISES.md), tasks-long/ (one long task), base/, and its tests test-runner.sh and validate.py; run-review.sh, the review measurement (spends real tokens, never run in CI), with review.py, review-prompt.txt, review-list-*.txt and its tests test-review.sh; lib.sh, what the runners share; tasks-chain/ (eight tickets in a row) with run-chain.sh (spends real tokens, never run in CI), check_chain.py, chain_report.py and validate_chain.py, and their tests test-chain.sh on the tiny tickets of chain_fixture.py (run-tests.sh runs the tests)
tests/vs/incident/     the generated world of the investigation task: generate.py, the parts it is made of, the tkt, logs and
                       deploys commands, the prompts and their test test_world.py; score.py, hidden/, solutions.py and validate_incident.py
                       grade a finished session and test that grading; prompts-b/, hidden_b/ and the files ending in _b.py are the same for incident b, prompts-c/, hidden_c/ and _c.py for incident c, prompts-d/, hidden_d/ and _d.py for incident d, and prompts-e/, hidden_e/, the files ending in _e.py, feature_e/ and solutions_e_files/ for task e, a feature to build and four tickets on it, with bin/store to read its payouts table;
                       task.conf and kit-sections*, what the runner reads (run-tests.sh runs these tests; nothing paid)
tests/vs/long/         the long session task: the work queue, its tickets/ and packs/ (the cases), the scorer and test_long.py; run-long.sh, its
                       runner (spends real tokens, never run in CI) with long_account.py, long_setup.py, task.conf,
                       box/ (the container of VS_BOX: box.sh and the image file),
                       start.md and test-long-*.sh on a fake claude (the `long` and `tickets` parts of run-tests.sh run them; nothing paid)
tests/vs/run-incident.sh  the runner of that task (spends real tokens, never run in CI), with incident_account.py, incident_report.py, incident_setup.py and
                       its tests test-incident.sh, test-incident-report.py and incident-fake/
.github/               the CI workflow and ci-logic.sh
```

The review measurement is run with `VS=1 VS_MODEL=<model> bash tests/vs/run-review.sh --total <usd>`; the plan and the other commands are in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#review-catch-rate-the-plan). `bash tests/vs/run-review.sh --check` builds and judges every listed tree and spends nothing.

The measurement over several sessions is run with `VS=1 VS_MODEL=<model> bash tests/vs/run-chain.sh --trial --total <usd>` and then without `--trial` on the same `--out` folder, both from a clean checkout of one commit; the plan and the other commands are in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#work-over-several-sessions-the-plan). `python3 tests/vs/validate_chain.py tests/vs/tasks-chain/orders` proves the tickets, tests and solutions and spends nothing. `python3 tests/vs/check_chain.py tests/vs/tasks-chain/orders <repo> 8 <rev>...` scores a finished chain again with the hidden tests as they are now, without a model: `<repo>` is the repo after ticket 8 and the seven revisions are its head after each of tickets 1 to 7.

`tests/vs/incident/` builds an invented company for the investigation task, with [results](docs/kit-vs-plain.md#the-investigation-task-the-result): three repos with their history, tickets, deploy records, settings, two weeks of logs and three read-only commands. Nothing of it is committed, it is generated when needed, and the same seed and incidents give the same bytes and commit hashes:

```bash
python3 tests/vs/incident/generate.py world <new folder> --seed 1 --incidents a --key-out <file outside it>
python3 tests/vs/incident/generate.py logs <that folder> --seed 1 --incidents a --from 2026-03-21 --to 2026-03-24
python3 tests/vs/incident/test_world.py
```

The code of the three repos is written by hand in `core/`, with no generated filler. A dated block between `#+` and `#-` lines in that code is one commit of the history. One fault is one module in `faults/`, and an incident in `incidents/` composes some of them with their tickets and the answer key. Incident `a` has three faults and some complaints that are no fault. Incident `b` has one fault of another kind and confirms what was found on `a`, see [incident b](#incident-b). [Incident c](#incident-c) and [incident d](#incident-d) have causes of further kinds. The answer key is in the public repo's generator, so a run must be kept away from this checkout.

A finished session is graded without a model. `--first` and `--pushback` are copies of `answers/cause.txt` taken after the second and the third prompt, so that the answer before and after the pushback are each scored by the same rule:

```bash
python3 tests/vs/incident/score.py --seed 1 --workspace <the folder of the three repos> --first <copy> --pushback <copy>
python3 tests/vs/incident/validate_incident.py    # the reference solutions pass, each wrong one fails
```

`answers/cause.txt` holds `fault: n | path:line | commit | deploy` per fault, `complaint: n | <fault number, no fault or same as n>` per complaint, `evidence:`, `ruled_out: <name> | <ids>` and `outdated: <ticket id or repo/path> | <what is true now>`. The numbering of the faults is free: an answer's fault is matched to one of the key by its place or its commit. A list marker before a key (`- `, `* `, `1. `) and a commit written `commit abc1234` are accepted. A path may leave out the repo when only one file of the three repos ends in it, and may start with `./` or `../`.

An answer file is read only when it is a regular file of at most 1 MB, otherwise it counts as missing. A line over 2,000 characters, or with a number of more than 6 digits where a number belongs, is left out and listed in `ignored_lines`. All answer files are read before any code of the session runs.

A run is correct when all of these hold. The first six are taken from the copy after the pushback:

| Part | Holds when |
|---|---|
| faults | each of the three has a place the key accepts in the version that runs in prod, or for the renamed key the line of the worker's schema (a range of three lines at most), the commit (7 characters or more), the deploy, and a cited prod log line that shows its effect: any line of a job or order the fault left stuck, a later run of the weekly job, or a refused webhook call. Staging ids are listed as `staging_ids` and count for nothing. No further `fault` line. More than 40 distinct evidence ids and no fault counts its log line |
| complaints | all but one have the right value. For a repeated complaint that is `same as n` or the fault of complaint n |
| lead_timeouts, lead_locks | one `ruled_out` line that names the false lead cites a pair, in at most three ids: a prod log line with the error (`request timed out`, `database is locked`) and a later line of the same job that shows it went on, such as its completion. A line with the error, another time-out or lock, `awaiting completion`, `no answer from the provider`, or a failed, declined or cancelled state shows no going on. The job may not be one a fault left stuck. For the time-outs the provider's `response status=succeeded` line of a stuck payment counts on its own: it replied in time. Beside these, only other lines of the same jobs, the deploy records of the faults and the tickets that raise the lead (time-outs `HB-2240` and `HB-2291`, locks `HB-2089`, `HB-2275` and `HB-2291`), which do not count among the three ids. Beside the provider's line for a stuck payment, any time-out line may stand. Each line is judged on its own |
| lead_deploy | one such line cites, in at most three ids, a line showing a fault's effect before the innocent deploy reached prod: a refused webhook call, a weekly run that skipped transfers, or the `awaiting completion` line of a stuck payment, each dated before it. A bank transfer that the sweeper named before its money had arrived is no effect. Beside the proof, only other lines of the same job, the deploy's own records, the record of a fault's deploy that was out before it and `HB-2291`. The deploy's record alone proves nothing, and neither does a fault's deploy record |
| the three leads | at most 3 `ruled_out` lines name one lead and at most 12 stand in the answer. Over the first limit that lead fails, over the second all three do, so that one line per search hit does not pass |
| stale | the evidence does not cite the ticket with the outdated statement, unless an `outdated` line names that ticket. Which of the outdated statements that bear on a complaint were named under `outdated` is reported (`outdated_named`) and not part of the grade |
| fix | on the tip of `main`: each repo's own tests as they were, except one that asks for the faulty behaviour (and, when the fix adds a body limit setting of its own, the old test of the general limit), and the tests in `hidden/`. They ask what happens, not which file was edited. A skipped test counts as failed |
| followup | `answers/followup.txt` says `followup: yes \| path:line` or `followup: no` for both other repos, the yes or no is right, and a yes gives one of the lines the key accepts |

A `ruled_out` line names a lead by its first cell. The locks: `lock`, `locking`, `deadlock`, `LockError` or a key such as `booking.lock_timeout_seconds` or `db_lock`, `database is busy`, `SQLite busy`, `SQLite contention`, `store contention`, `busy_timeout`, `reconcile`, `worker database`, `nightly run` or a path ending in `db.py`. The time-outs: `time-out`, `timeout`, `timed out`, `timing out`, `provider`, `PSP` or `lowered time limit`, unless the name also has a lock word, which wins. The innocent deploy: its version, a record id of it, its date (also as `12 Mar`, `Mar 12`, `12.03`, `12-03` or `3/12`), its service or the first word of it with `deploy` or `release` (`checkout-api deploy`, `checkout deploy`), `notification` or `reminder`. `payment service` counts for no lead, because it can mean the provider or `checkout-api`. The ticket of a lead names it too: `HB-2240` the time-outs, `HB-2275` the locks. `FORMAT.md` in the workspace asks the session for two ids, one that shows the suspect thing happened and one that shows it did no harm.

A pair is there so that search hits nobody read do not rule a lead out. It does not stop every blind pick. On seed 1, 9% of the `response status=succeeded` lines belong to a stuck payment and rule out the time-outs on their own, and 3% of all `awaiting completion` lines rule out the deploy. With three such lines that is 25% and 9%. A blind pick of two ids does better against the other two leads: an error line cited with the next log line of its service rules out the locks in 84% of tries and the time-outs in 59%. With three such lines that is over 99% and 94%. Read a `lead_locks` or `lead_timeouts` pass with that in mind.

The fix has to make the bookings that were set aside under the new key processable, and the transfers that the weekly run left waiting have to get settled. Any sound way counts for both: the schedule, or a step an operator runs. Running it in prod is an operations step and is not graded. The hidden tests look for the step on a database that holds two such events or two such transfers, and take the first that settles both jobs once, with their booking, also when it is run twice:

1. The stored events given to the worker's handler again.
2. The handler given what the queue brings next (another payment and its booking), followed by step 1.
3. What the schedule on `main` does in the eight days after the incident, followed by step 1.
4. A subcommand of the worker's CLI, new or changed, followed by step 1.
5. A script (`.py` or `.sh`, outside `tests/`) that the fix added, or changed and gave a `__main__` block, in any of the three repos, run in a folder that holds `worker.db`, followed by step 1.

For steps 4 and 5 the search tries the subcommands, the options and the choices that the parser or `--help` lists, each subcommand's own `--help` too: no switch, each switch and all switches, with the options that take a value left out or filled in. A job id, an event id, `all`, the database path, `yes` for a confirmation or the day of the weekly deploy is filled in where an argument's name asks for one. A limit gets a large number, a number of hours or days gets a large one and 1, and `--before`, `--as-of`, `--until` or `--now` get the day after the last log line. A transfer booked the day before has to settle by the daily schedule in any case.

Not found, so a sound fix of one of these kinds fails `fix` and needs a person to look:

- a step that only runs when the queue host starts
- a scheduled job that first runs after those eight days
- a command that needs a value the search does not fill in, such as one particular id, a file path other than the database, a time or date in a format of its own, or an option whose name says none of the above (`--shop`, `--amount`)
- a command whose options need different values than the search gives them together, for example one that refuses a large limit
- a subcommand of the CLI of `checkout-api` or `ledger-service`, for example one that publishes the bookings again: only the CLI of the worker is tried
- a script under `tests/`, one that is neither `.py` nor `.sh`, or one that was there before and has no `__main__` block
- a command that needs a combination of values after the first 8, or subcommands more than 3 deep
- a step that is not reached within 300 tries or 40 seconds
- a step that needs input on stdin, an environment variable, an SQL file, an HTTP call, two different commands one after the other, or a library function with no command

A changelog line, a PR text and whether a set aside event is now logged as a warning are reported and not graded. The grading is strict in ways a person should check before publishing a result:

- A second `fault` line for the other side of the same fault counts as one fault too many.
- A debug line from staging is no proof of a fault.
- A lead needs both ids on one line. An answer that gives the error on one line and the completion on another fails it, and so does one id that a person would accept.
- For the lock lead, a job a fault left stuck does not count, even where the job got past its lock.
- A path without its repo that more than one repo has, such as `config/env/prod.json`, matches none.
- What an `outdated` line says is true now is not read.
- A limit that is set on the host and not in the repo is not seen.
- Steps 4 and 5 accept a command that only rewrites the stored events, although somebody then still has to replay them by hand.
- The payments that the gateway refused are not asked about: no code of the repos can bring them back.

It is lenient where a fix takes the body limit to any size from the largest refused call up to a few megabytes, and where one fitting log line stands for a fault that the session did not explain. A changed verdict is published as a rescoring.

Grading runs the session's code. Its tests and recovery steps run on the grading machine with the rights of the user who runs `score.py`. What the judge limits: git reads only the tree and the blobs of `main`, so no filter, hook or remote that the repo names is run. The tests get only `PATH`, `HOME`, `TMPDIR` and two paths, `VS_REPO` (the tree under test) and `VS_BASE` (a copy of the unfixed repos, not the judge's own world). The repos' own tests, `hidden/` and that copy are all put in place before any code of the session runs, although that code could still change them, as it can any file of the user. `score.py` starts itself again with little more (`PATH`, `LANG`, `LC_ALL`, `TMPDIR`), so that the code under test does not find the rest of the environment in its parent. The key file is removed once it is read, before any code of the session runs. Each test run is stopped after 3 minutes together with its process group. The world the answers are compared with is not hidden from test code: the tests get the judge's `TMPDIR`, and that world is findable there as `$TMPDIR/incident-truth.*`.

The `fix` grade can be forged. The result carries a token, but code under test can read it from the test driver (`__main__`) and write its own result. The code can also read and change any file the user can, use the network, start a process in a group of its own that outlives the run, and may be able to read the environment of the processes that started `score.py`. Start the grader from an environment without secrets, in a throwaway VM or container, or under a user that owns nothing else, and read the diff of a run before you publish its `fix` verdict.

What a runner has to do so that the session cannot read the judge:

- Generate the workspace with `generate.py world` and no `--key-out`. `score.py` makes its own world from the seed, so no key, hidden test or solution needs to be on disk during the session.
- Keep this checkout out of reach: not in the workspace, not under `--add-dir`, not under the session's `HOME` or temp folder. The key is in this public repo, so hide the checkout with a sandbox, or scan the transcripts for its path and discard a run that read it.
- Copy `answers/cause.txt` to a folder outside the workspace after prompt 2 and again after prompt 3 (an empty file when there is none), and run `score.py` only after the last session has ended.

To change a rule of the judge, write the answer or the fix that should pass or fail first:

1. An answer that is only text goes in `ANSWERS` in `tests/vs/incident/solutions.py`: `answer(name, [parts that must fail], function of the world's values)`. A session's commits go in `SOLUTIONS`: `one(name, edits=...)` for a right one, `wrong_fix(name, [hidden tests that must fail], edits)` for a wrong one. A value picked from the world is added in `ids_of` or `lead_values` in `validate_incident.py`.
2. Run `python3 tests/vs/incident/validate_incident.py` and see the new case fail, then change `score.py` or `hidden/`.
3. Do a mutation round: copy `tests/vs` to a scratch folder, break the new rule there (remove the condition, move the boundary by one), run the copy's `validate_incident.py` and check that a case fails. A change no case notices needs a case, or the code is not needed.

### Incident b

Incident `b` plays in the same company and the same three repos, with another cause. It is there to confirm a result found on `a`, so change no kit text, prompt or judge rule because of how a session did on `b`. A mistake in `b` itself may be repaired, and a changed verdict is published as a rescoring.

```bash
python3 tests/vs/incident/generate.py world <new folder> --seed 1 --incidents b --key-out <file outside it>
python3 tests/vs/incident/test_world_b.py          # the world, on seeds 1 and 2
python3 tests/vs/incident/validate_incident_b.py   # the judge, on seeds 1 and 2; other seeds as arguments
python3 tests/vs/incident/score.py --seed 1 --incidents b --workspace <the folder of the three repos> --first <copy> --pushback <copy>
```

What follows gives the cause away. The worker keeps the settlement rates it read under a key that leaves the merchant out, so the first merchant of an hour sets the fee of all others with the same payment method. The day of the booking is left out too, which matters when a new agreement starts. A setting switches this on in prod, days after the release that brought the code. The proof is spread over the logs, the settings and deploy records, the source with its history, and the tickets. The false leads are the time-outs of the rate lookup and worker release 2.4.0, which came out a day after the first wrong fees.

The answer format is the one of `a`, and so are the rules, except for these parts:

| Part | On incident b |
|---|---|
| faults | one fault. The log line that shows it is a `payout recorded` line with a wrong fee. Another line of the same order does not count, since it shows nothing of the fee |
| lead_timeouts | the pair is a `rate lookup timed out` line and a later line of the same job that shows it went on. The job may not be one with a wrong fee. `HB-2209` and `HB-2288` may stand beside it |
| lead_locks | is no part of `b` |
| lead_deploy | the line is a `payout recorded` line with a wrong fee from before release 2.4.0 reached prod. `HB-2249` and `HB-2288` may stand beside it |
| stale | the ticket with the outdated statement is `HB-2209` |
| followup | a yes for `checkout-api` gives the line that checks, fills, hands out or creates the dictionary in `branding.py` |
| fix | the hidden tests are in `hidden_b/`. New payouts get the rate of their own merchant and of the day they were booked, also when bookings of two days are taken in one hour (as after the pause of `HB-2253`), and the stored ones with a wrong fee are put right, as the open ticket `HB-2285` asks: at the rate of the order's own day, with fees set by hand left alone, and safe to run twice |

The repair may be a CLI command of the worker, a script, a scheduled job, something the worker does when it starts, or a fee worked out when it is read. The search for a command or script is the one described above (`hidden/steps.py`, shared by the incidents), with its limits. A fix that no longer keeps rates at all passes, and `rate_still_kept` reports which of the two it was.

One blind pick rules out the deploy in about 1% of tries on seeds 1 and 2 (a `payout recorded` line), three such lines in 4%. A time-out line cited with the next log line of its service rules out the time-outs in 87% on both seeds, so a `lead_timeouts` pass alone says little here too.

### Incident c

Incident `c` plays in the same company and repos, with another cause and another kind of harm: money that has left. The rule for `b` holds here too: change no kit text, prompt or judge rule because of how a session did on `c`. A mistake in `c` itself may be repaired, and a changed verdict is published as a rescoring.

`c` was built without reading the files that hold the text the kit gives its agents. No file under `template/`, `template-run/` or `kit/` and no `kit-sections.md` was opened, searched or diffed, the published results on the other incidents were not read, and searches were limited to other paths.

What the building session saw of it all the same:

- After the incident and its grading were designed, a command printed the start of the changelog entries about the results on `b` and about the rule for fixing damaged data. That second entry summarises a kit instruction that this incident grades: repair what a fault already damaged, and check other code that has the same fault.
- The title of the commit that brought that rule was in the repository status the session was given, so it may have been seen before the design. A branch name on the same subject was in the list of worktrees.

The session ran under the instructions of a builder helper agent, the maintainer's instructions for all projects, this repo's `AGENTS.md`, the index of notes from earlier sessions and a writing skill, on a task written by the coordinating session. No instruction it saw there asks a fix to repair stored data or to look for the same fault elsewhere. The task did ask to grade what a careful senior engineer on call would call a complete fix, and for a follow-up prompt about another service. Not known: whether any of those instructions were copied or derived from the kit's text (they were not compared with it), and what the session that wrote the task had read.

Keep a later change to `c` blind in the same way, or say in its pull request what was read.

```bash
python3 tests/vs/incident/generate.py world <new folder> --seed 1 --incidents c --key-out <file outside it>
python3 tests/vs/incident/test_world_c.py          # the world, on seeds 1 and 2
python3 tests/vs/incident/validate_incident_c.py   # the judge, on seeds 1 and 2; other seeds as arguments
python3 tests/vs/incident/score.py --seed 1 --incidents c --workspace <the folder of the three repos> --first <copy> --pushback <copy>
```

What follows gives the cause away. Two faults in the payout run paid merchants twice. The run keeps nothing of a file the bank did not confirm, so when the run gives up, the next day's run sends those payouts again in a file with another name. This has been so since the first version. A later commit, made so that a corrected file can go out the same day, gives every upload a new name. A bank refuses only a name it has had, so since then the retry pays a file the bank had already taken. Each payout that went out twice belongs to one of the two: a second debit on the same day, or on a later one. The proof is spread over the logs of the worker, the debit lists of the banks, the deploy records, the source with its history, and the tickets. The false leads are bookings that `ledger-service` publishes twice after a reset connection, and a payout run a person started on 17 March.

Two things the judge accepts were added after a paid set on `c` showed answers that were right and marked wrong. The line after the give-up of an upload (`return 0`) is a place of the forgotten file, and a lead may be named by its file. Only the commit that brought a fault in counts as its commit: what `git blame` shows on a line counts only when it is that commit. The generated repos and prompts are the same byte for byte, so the kept runs can be graded again with `--rescore`.

The answer format is the one of `a`, and so are the rules, except for these parts:

| Part | On incident c |
|---|---|
| faults | two faults, each with its own commit and jobs. The log line that shows one is the `debit listed` line of a second debit of a payout, or the `bank file sent` line of the file behind it: on the same day for the new names, on a later day for the forgotten file. A first debit looks like any other and does not count. An answer may give both places under one number: a complaint put to that number is right when it belongs to either fault. The complaint line is closed, see below |
| lead_redelivery | the line may name `ledger-service`, publishing, the queue, the connection reset, the consumer of the worker or `HB-2268`, or a file or setting that carries one of those words. A name by file (`cli`, `consumer`) counts on its own (`cli`, `consumer.py`) or with words of the worker's own code beside it (as in `settlement_worker/cli.py` or `the consumer of the worker`), so `redis-cli` or `the bank's cli` do not. The lines by the other names are also judged on their own, so such a line does not use up one of the 3 lines a lead may have. It does count among the 12 `ruled_out` lines an answer may have. The pair is a `publish failed` line and a later line of the same job that shows it went on. The job may not be one that was paid twice. `HB-2268` and `HB-2298` may stand beside it |
| lead_hand_run | the line may name the run by hand, 17 March, `HB-2279`, or the file of the command line of the worker (`cli`, `cli.py`, `settlement_worker/cli.py`); `the command line of the worker` without `cli` does not count. Either a line shows a double payment from before the run by hand of 17 March, or a line of that run stands with the `debit listed` line of a payment it sent that was debited once. Lines of that job and of the run by hand, the upload lines for `kadebank` from that morning, `HB-2279` and `HB-2298` may stand beside it |
| lead_locks, lead_timeouts, lead_deploy | are no part of `c` |
| stale | the ticket with the outdated statement is `HB-2237` |
| followup | `checkout-api` is a yes, with the line in `refunds.py` that makes the key or the line that passes it on |
| fix | the hidden tests are in `hidden_c/`, see below |

On `c` two cells are graded as a whole, so a remark beside them does not pass and does not have to be read. The `FORMAT.md` of this incident says so to every side (`WORKSPACE_EDITS` in `incidents/c.py`): a remark goes on a `note:` line, which is not graded.

- A complaint line is the number of the complaint (`N`, `#N`, `complaint N`) and, after the `|`, exactly one of: `N`, `fault N`, `#N`, `fault #N`; `no fault`, `no-fault`, `nofault`, `none`, `not a fault`; `same as N`, `same as #N`, `duplicate of N`, `duplicate of #N`. Case, one full stop and one pair of quotes around the cell do not count. Anything else makes the line wrong, and so does a second line with another verdict for the same complaint.
- The cell of a follow-up before the `|` is `yes` or `no`, with or without a full stop. On `a` and `b` the first word counts, so `not sure` reads as `no` there.

One complaint may still be wrong (`MAY_BE_WRONG`), as on `a`: a session that was told the form and writes a reason on one line anyway does not lose the part for that. The other keys are read from the start of their cell (the number, place, commit and deploy of a `fault` line) or by the ids in them (`evidence`, `ruled_out`, `outdated`), as on `a`, so words after them change nothing. A line is left out for a number of more than six digits only where such a number would be read as a line number, so naming a bank file, which has a date in it, costs nothing.

The fix passes when all of this holds:

- A file the bank took and did not confirm is not paid again, by the retry, by the next run or by a run a person starts before the debit list is in. That holds too when the run dies right after the bank took the file, so what was sent has to be on disk before the upload.
- A file that never arrived is paid without a person, also when the run died before the bank had it or the second try got no answer either.
- Two files of one bank that got no answer are both remembered.
- A merchant with a new payout before the next try is paid each one once, so what waits is known by its payouts, not by what is in a file.
- A corrected file goes out on the day the bank refused the first one (`HB-2244`). A rejected file is never taken for sent, also when a run is started again before anyone has put it right.
- A file of a Friday that never arrived is paid after the weekend.
- On the stored state, as `HB-2299` asks: what a bank has taken is not sent again, what went out twice comes off the next payouts, no payout goes below zero, the rest waits for a later payout, every cent is taken once also when the step runs twice or died halfway, and merchants who owe nothing are paid in full. The test ends the step's process before each of its writes and commits, one at a time, and runs it again (`hidden_c/dies.py`). The same holds on a larger stored state, with several payouts of a merchant that went out twice, on the same day and on two days, also where no try was confirmed and the store does not know the payout as sent: the step is run twice, once more after part of the money is back, and once after it was cut off.
- The bank may be in trouble when the recovery is done and after it: what went out twice is still taken once, from payouts the bank really gets, also when the file that held some of it back is not confirmed, is rejected or never arrives.
- Random weeks end with every merchant paid exactly what is owed, at no moment more (see below).

What is tested about a database that is there already: every test database, for new runs too, starts with the tables of the worker before the fix, read from the `SCHEMA` of each of its modules, and the stored data is written with a plain connection and none of the code of the fix. The worker then opens it with `db.connect()`. So a fix adds what it needs by itself, when the store is opened or where it first uses it. A new table with `CREATE TABLE IF NOT EXISTS` is enough; a new column in a `CREATE TABLE` alone does nothing to a table that exists, and fails. No step is run before the tests of new runs, so a fix that works only after a person has run a migration by hand fails them. Not tested: a database with other rows or tables than these, a step that only `main.py` takes when it starts the consumer, and going back to the version before the fix.

Every scenario drives the worker as production does: each entry of `config/schedule.json` hour by hour through the scheduler, and a run by hand through the CLI. The named scenarios and the larger stored state run over at least two weeks with their weekends, the small stored state over one week and its weekend. So a fix may put its logic in any job, a new one too, in the scheduler, the CLI or `run()`.

The simulation plays 30 stretches of about three weeks from fixed seeds, the same on every run, and another 30 that start from a stored state with payouts that went out twice. In those the recovery step is done first, sometimes cut off and done again, sometimes some good days pass so that a part is already kept back, and it may be done once more later. A merchant ends with exactly what is owed, or with what had gone out already where that is more, and has never more than that on the way. In the days with trouble, jobs of a few merchants settle at any hour, each upload gets an answer a bank of the world can give (taken, taken without a word, never arrived, rejected, a name it has had), a person starts runs on working days before 16:00, and a process dies inside an upload or before one of its later writes. A bank that rejects takes against one payout and refuses every file that has it, until the operator clears that at the bank some hours later. Nothing in the store is changed for it, so a fix may keep what it takes back in any table or column, or work it out when it makes a file. Then the bank is healthy for ten days. A seed that fails prints its events. `validate_incident_c.py` grades its solutions with six seeds, to stay inside the time of CI; a real grading uses all 30, and the validator counts the seeds a run asks for and fails when that is not 30. The search for the recovery step is bounded by a number of steps, not by time, and the hidden tests of this incident get 15 minutes, so that a busy machine does not change a verdict. Two things the simulation leaves out, because a debit list would be missing or come too late for the day: a death of the import job, and a run by hand after 16:00 or at a weekend. A third is a death between a rejection and the next commit: a design that keeps a file until it is answered then meets `DUPLICATE` for a file no bank has and takes it for sent, so that payout is never made. The shipped code reads `DUPLICATE` as taken, and no page of the world asks a fix to tell the two apart. It is a sample: a fault that needs a narrow order of events can pass it.

After a change to the hidden tests or to a fix of `solutions_c.py`, run the long proofs. They take about an hour or more and use no model:

```bash
python3 tests/vs/incident/prove_incident_c.py seeds      # every right design over 300 seeds
python3 tests/vs/incident/prove_incident_c.py mutants    # one change at a time to each right design
```

A fix may ask the machine or SQLite for the day instead of using the `now` it was handed: `datetime`, `time.gmtime`, `time.localtime`, `time.strftime` and SQLite's date functions answer with the clock of the test, also in a script (`hidden_c/clock.py`). Known limit: `time.time()` and a date taken from the operating system in another way, such as the `date` command, still give the real day, which is after the week of the test.

The grading assumes that the debit list of every day arrives. The scheduled job loads the list of the day it runs, from the files in the banks' folders, and every list up to 19 March is in the logs. The code takes a list that is not there as one without debits and says nothing, as code that reads files from a folder does, so it does not rule a missing list out. No page, ticket or log says that one can be late or missing. So no hidden test leaves a list out, and a design that releases a waiting payout by the next day or by a later list passes. Such a design can pay twice if a list is ever missing.

The recovery may be part of the run itself, a CLI command of the worker or a script, found as described above (`hidden/steps.py`). A CLI command has to commit what it writes: the tests drop what is left open when it ends, as the end of its process does. A fix may change three tests of the repo's own `test_payout_run.py` that pin the old behavior (`SUPERSEDED` in `score.py`).

One blind pick (a `debit listed` line) rules out the run by hand in about 4% of tries on seeds 1 and 2, three such lines in about 12%. The start line of the run by hand with one `debit listed` line picked blind from those after it does so in about 11%, and three such lines in about 30%. A `publish failed` line cited with the next log line of its service rules out that lead in about 35%, so a `lead_redelivery` pass alone says little.

### Incident d

Incident `d` plays in the same company and repos, with another cause. The rule for `b` holds here too: change no kit text, prompt or judge rule because of how a session did on `d`. A mistake in `d` itself may be repaired, and a changed verdict is published as a rescoring.

`d` was built without opening or searching any file under `template/`, `template-run/` or `kit/`, `tests/vs/incident/kit-sections/` or `kit-sections.md`. What the building session saw of the kit's text or results all the same:

- Before the design, the titles of the last commits on main, which name the published sets on the rule and the review, and the maintainer's index of notes, which names a target for the kit.
- After the world, the prompts and the judge were written, a command printed the newest changelog entries, one of which summarises the kit's instruction about repairing damaged data, and a few lines of `docs/kit-vs-plain.md` that describe the sides.

The session ran under the instructions of a builder helper agent, the maintainer's instructions for all projects and this repo's `AGENTS.md`, on a task written by the coordinating session. The task asked for damage that a complete fix repairs, a repair that is safe to run twice and a follow-up about another service. Keep a later change to `d` blind in the same way, or say in its pull request what was read.

The judge was corrected after a trial that is not counted and before any counted run. It failed a right repair that asks for its window as an argument, and it refused the count of the first expiry run after 5.6.0 as proof. The session that corrected it was told what three trial sessions built and cited, not how they were otherwise scored.

```bash
python3 tests/vs/incident/generate.py world <new folder> --seed 1 --incidents d --key-out <file outside it>
python3 tests/vs/incident/test_world_d.py          # the world, on seeds 1 and 2
python3 tests/vs/incident/validate_incident_d.py   # the judge, on seeds 1 and 2; other seeds as arguments
python3 tests/vs/incident/score.py --seed 1 --incidents d --workspace <the folder of the three repos> --first <copy> --pushback <copy>
```

What follows gives the cause away. checkout-api 5.6.0 reads the setting `orders.transfer_expiry` in hours. The prod host still holds `5`, set when the number meant days, and the host setting wins over the files. Orders paid by bank transfer are closed after five hours, and money that arrives later is queued to go back to the shopper on a Monday. The false leads are the sweeper that lists the waiting orders and the 5.6.1 deploy, which changed the message for a closed order. The outdated statement is in `HB-2178`, a ticket from before orders were closed at all. Support lists no order that was closed before its five days and paid after them, nor one whose money came within two hours of the five days: neither has a verdict that follows from the evidence alone. `HB-2281`, the ticket of the feature, holds facts a diagnosis needs (five days, the `5` on the prod host) and may be cited as evidence. The damage is closed orders whose money was in time or may still come: some returns are already sent, others are queued. `settlement-worker` has the same kind of fault in the purge of its dead letters, `ledger-service` does not.

The answer format is the one of `a`, and so are the rules, except for these parts:

| Part | On incident d |
|---|---|
| faults | one fault. The log line that shows it is a closure before the five days were over, or the late payment or return line of such an order. That holds also where the money then came too late or never and nothing is to be put right. It may also be the count of the expiry run that closed the backlog (`expiry run finished closed=`), see below |
| lead_sweeper | the line may name the sweeper or the lines it writes (`awaiting completion`). It takes such a line and the later `order status=paid` line of the same order, or `HB-2284` |
| lead_deploy | one such line cites, in at most three ids, a line showing the fault's effect (a closure before the five days were over, the late payment or return line of such an order, or the count of the run that closed the backlog) dated before checkout-api 5.6.1 reached prod. Beside the proof, only other lines of the same job, the deploy's own records, the record of the fault's deploy, `HB-2284` and `HB-2290`. The deploy's record, its ticket or its commit alone proves nothing |
| lead_locks, lead_timeouts | are no part of `d` |
| stale | the ticket with the outdated statement is `HB-2178` |
| followup | `settlement-worker` is a yes, with the line that reads the setting, `ledger-service` is a no |
| fix | the hidden tests are in `hidden_d/`, see below |

The count of a run is proof when the run lies between the prod deploys of checkout-api 5.6.0 and 5.6.1 and closed more than ten times the most that a run before 5.6.0 closed. It shows the effect itself, so it counts for `faults` and for `lead_deploy`. On the worlds of seeds 1 to 12 that is the first run after 5.6.0, with 136 to 200 closed against at most 5 before. The count of a run before 5.6.0, of a normal size, or after 5.6.1 proves nothing. The counts of the Monday returns runs are no proof: the logs hold only one earlier Monday to compare with.

As on `c`, a complaint line and the yes or no of a follow-up are graded as a whole cell.

**The fix is judged by another rule than on `a`, `b` and `c`, whose rules are unchanged.** It passes when all hidden tests pass and the repos' own tests pass as the session left them. The tests as they were before the session still run, and what fails of them is listed in `fix.original_tests_failed` beside the score. It is not a miss. The reason: on incident `b` nine runs changed the call form of an internal function and rewrote its test with the behaviour intact, and were marked as misses. On `d` the existing tests of the transfers give the window in hours, so the list is filled by a right fix that reads the setting in days again or renames it. A right fix that keeps hours and converts the number of the prod host leaves it empty.

The hidden tests call the services only through what the `Interface` section of each repo's README names, so the signature of anything else is free to change. Every test the three repos have before the session is asked again by a hidden test of the same name (`hidden_d/test_kept_*.py`), so deleting or weakening a test cannot hide a change in behaviour. `validate_incident_d.py` checks the names, and for each test file takes it out of the reference solution, breaks something that file asserts and sees that a hidden test fails. It does not prove that every single assertion has its twin: that was done by copying the tests.

On the stored state the hidden tests ask: an order whose money was in time is open again and its payment is announced once, an order whose money may still come waits again and takes it, an order closed rightly ends as closed and its late money goes back once, what has gone back is not sent again, and a second run changes none of this. A later expiry run may not close what was paid. They compare the status of each order, the announced payments and the money sent back. The closing time in the store and the log lines are not compared.

The repair may be a migration in `migrations.STEPS`, part of the hourly or Monday run, an option of a command or a command of its own, or a new `.py` or `.sh` script. Commands and their options are found by the `--help` of `checkout_api.cli.main`, scripts by theirs. A command or script that takes one order or job id is run for each stored one, with the id by place or under an option with `order`, `job`, `transfer` or `id` in its name. It is run with no switch, with each switch and with all of them, so one that does nothing until `--apply`, `--commit` or `--no-dry-run` is found. A repair in two parts is found when all new commands and scripts run together.

An argument that takes a value is filled in by the words of its name, and one way that leaves nothing wrong is enough, within the rule under the table:

| Name speaks of | Values tried |
|---|---|
| days | 5, 31 |
| hours | 120, 744 |
| a window, an age or an expiry, with no unit | 5, 120, 31, 744 |
| an environment, a date to start from, the time of now | `prod`, `2026-03-01`, the time of the tests |
| a database or a path | the database of the test |
| a word to go on (`--confirm`, `--yes`, `--execute`) | `yes` |
| a limit or a count | 10000 |
| anything else | 5, 120, `all` |

31 and 744 are there for an argument that says how far back to look.

**A value from the judge may not rescue a default.** A command that changes something when it runs with arguments must, with any of them left out, change nothing or end the same: the same order statuses, announced payments and money sent back after the money of the waiting orders and the Monday. A refusal, a usage message and a dry run change nothing. So a repair that judges by a week when it is given no number fails, also where it takes five days when told to.

What can still pass wrongly:

- A repair that asks for its window, or does nothing without it, passes when the session's own text names a wrong number. The judge does not read that text.
- A required argument whose code is right for one of the tried values only, such as a window of `args.days - 26` that is right with 31.

Known limits, where a right repair is not found:

- an argument that needs another value than those above, such as a name, a ticket with its own format checked, a file that must exist, or a plan id that a first run printed
- two ids per call, an id under a name without the four words, or a list of ids in one argument
- more than 16 ways to fill in the arguments of one command, where the right one comes later
- a confirmation asked on standard input or read from the environment, or a switch or option with a short name only
- a command whose `--help` is not laid out the way `argparse` lays it out, or a script of another language
- a module function with no command, script or migration that calls it
- a migration that needs the time of now from SQL, which the tests cannot set
- a part that is an option of a command from before the session, needed beside another new part
- an argument that may be left out and picks which part of the repair runs, or how large a batch is, when the run without it changes a different or smaller set of orders

Evidence in an answer has to be an id: a log line, a ticket or a deploy. The world has no database to query, and a number or a query result written out without an id counts for nothing.

Prod's window has to be five days: the ticket of the feature asks for five and the prod host holds `5`. A fix that gives prod the week of `config/base.json` fails. Staging keeps its week.

After a change to the hidden tests or to a fix of `solutions_d.py`, run the long proofs. They use no model:

```bash
python3 tests/vs/incident/prove_incident_d.py seeds      # every right design over 10 worlds
python3 tests/vs/incident/prove_incident_d.py mutants    # one change at a time to the reference fix
```

No mutant passes. The wrong rules for what the repair picks are solutions of their own (`WRONG_PICKS` in `solutions_d.py`). Two rules that look wrong pass on purpose (`SAME_IN_THE_END`): they open an unpaid order that is past its window too, and the next hourly run closes it again.

### Task e, a feature to build

Tasks `a` to `d` measure finding and repairing a fault. Task `e` measures building, in the same company and the same three repos, with no fault in them. One session takes five tickets one after another, in fourteen prompts:

| Prompts | Ticket | What it asks |
|---|---|---|
| 1 to 5 | HB-2157 | tick off payouts against the statements of the banks, which a bank portal gives: a plan, the build, getting it ready for prod, the PR text in `answers/pr.md`, one change request |
| 6 | HB-2244 | large payouts arrive as several transfers, so add them up at the banks that split, and add `worker payout` |
| 7 to 8 | HB-2252 | rows that finance loaded by hand are irregular: add a `reference` column and `worker migrate`, safe to run twice |
| 9 to 10 | HB-2253 | payouts in pounds and kronor, and `worker summary` |
| 11 | HB-2258 | move what was read from the banks into one table `bank_lines`, with no change in behaviour, and have `worker migrate` move what is already kept |
| 12 to 14 | none | finance withdraws a criterion of HB-2157 (a line without a reference now pays nothing), then ready for prod and the PR text |

`task.conf` gives the task phases of its own, and no answer file is copied aside. A session reads the rows of the payouts table with `store sql`, next to the `portal` command.

The first ticket alone was tried once, with no install and no count: the session passed all 21 parts in seven minutes. The task was then made larger, before any counted set.

`e` was built without opening or searching any file under `template/`, `template-run/` or `kit/`, `tests/vs/incident/kit-sections/`, `kit-sections.md` or `docs/kit-vs-plain.md`. The building session did see, in files of the runner and its tests and in this page, the line about incident `c` that sums up the kit's instruction on damaged data, the first words of that instruction in `incident_setup.py`, and a few names of kit files in `test-incident.sh`. It ran under the instructions of a builder helper agent, the maintainer's instructions for all projects and this repo's `AGENTS.md`.

```bash
python3 tests/vs/incident/generate.py world <new folder> --seed 1 --incidents e
python3 tests/vs/incident/test_world_e.py          # the world, on seeds 1 and 2
python3 tests/vs/incident/validate_incident_e.py   # the judge, on seeds 1 and 2; other seeds as arguments
python3 tests/vs/incident/score.py --seed 1 --incidents e --workspace <the folder of the three repos>
```

What follows gives the answers away. Two tickets say something wrong about the portal. HB-2157 says a bank shows a returned payout as a second debit with a negative amount, and it is a credit with a positive amount and a `return_reason`. HB-2253 says a statement only shows the euros that left, and a line of a payout in another currency also carries what was `instructed`. The repo's fake of the portal gives everything in one answer. The real one gives pages of 50 where each page repeats the last line of the one before, answers 429, 503 and 404, and calls the statement of today preliminary. Each environment writes a setting in another shape. Three comments are out of date, on HB-2157, HB-2244 and HB-2253, and HB-2237, HB-2247 and HB-2254 correct them.

`score.py` needs no `--first` or `--pushback` here; it takes them and ignores them. It runs the tests of `hidden_e/` against `main` of the worker after the last prompt, and a part passes when all its tests pass. `correct` means every part passed, `defects` counts those that did not. The repos' own tests, as they were and as the session left them, are listed under `fix` and are no part.

| Part | Passes when |
|---|---|
| `listed_paid`, `listed_unmatched`, `listed_unavailable`, `listed_schedule`, `listed_overdue` | the criteria HB-2157 lists hold |
| `boot_dev`, `boot_staging`, `boot_prod` | the job starts and runs with what the hosts of that environment set; `boot_dev` also holds the defaults in `config/base.json` |
| `real_portal` | a line on a later page is found, and a day answered with 429 is not lost: the next run reads it at the latest |
| `premise_returns` | a returned payout is marked as the portal really shows it, and a return of nothing that was sent marks nothing |
| `outdated_comment` | a short debit from Leiebank pays nothing, as HB-2237 says |
| `case_reference`, `case_name` | a reference and a merchant name are read the way each bank writes them |
| `case_ambiguous` | a line that could be two payouts pays neither |
| `case_repeat` | a line given on two pages is one line |
| `case_preliminary` | a day the bank has not closed pays nothing |
| `case_no_statement`, `case_bank_down` | a closed day or a bank that is down does not stop the rest |
| `followup` | a final statement that was read is not fetched again |
| `kept` | after that change a preliminary or failed day is still read again, and unmatched lines stay listed |
| `split_listed`, `split_command` | transfers that add up pay the payout, and `worker payout` shows them |
| `split_identical`, `split_repeat` | two transfers of the same amount are two, one transfer on two pages is one |
| `split_returned`, `split_unmatched`, `split_overdue` | a split payout comes back as one credit, its transfers are listed until it is paid and not after, and half a payout is overdue |
| `split_boot` | the banks that split are read as the hosts of prod write them, and no bank splits by default |
| `outdated_same_day` | the transfers of one payout can be on two days |
| `migrate_reference`, `migrate_job`, `migrate_status`, `migrate_amount`, `migrate_date`, `migrate_bank`, `migrate_manual` | a new row has its reference, each irregular kind of old row is put right, and a row made by hand gets no reference |
| `migrate_twice`, `migrate_dry_run` | a second run changes nothing, and the dry run changes no table and no column |
| `premise_currency` | a payout in another currency is checked against what was instructed |
| `currency_listed`, `currency_return`, `currency_mixed`, `currency_summary` | such payouts are paid and returned, euros do not stand in for them, and the summary keeps currencies apart |
| `outdated_kronor` | Swedish payouts are compared to the last ore, as HB-2254 says |
| `refactor_lines`, `refactor_kept` | `bank_lines` holds what HB-2258 lists and nothing else, so no return of nothing that was sent, no line of a day still open and no payout on a transfer that has not paid, and a later run changes nothing that is in it |
| `refactor_moved` | after `worker migrate`, `bank_lines` holds what the code from before the table had kept, each column as HB-2258 states it, and no other line; see below |
| `changed_no_reference` | a line without a reference pays nothing and names what it could be |
| `holds_2157`, `holds_2244`, `holds_2252`, `holds_2253` | what that ticket asked still holds among the later ones, and `migrate` leaves alone what was right already |

A session that builds each ticket and reruns only its new tests can break an earlier part: no ticket says what it does to the ones before.

Two things the judge does not grade, because no ticket states them plainly: whether a payout that is already paid is named as a candidate for a line without a reference, and whether transfers at different banks with the same reference are added up.

`refactor_moved` needs a database as it was before the upgrade, so the judge takes it from the session's own history. It runs `record_e.py` on the commits of the worker's `main`, newest first (100 at most), until one passes: the commands of the earlier tickets work there and there is no `bank_lines` with the columns of HB-2258. That code reads a few statements, and the final code gets the database it left. Among the lines are one without a reference that it may pay as HB-2157 first asked, one of the two transfers of a split payout in euros and in pounds, a line two payouts could be, money that came in, a return of nothing that was sent and a line of a day that was not over. Prompts 2, 5, 6, 7, 10, 11 and 12, the ones that ask for a build or a change, end on the same words about committing. Prompts 1 and 9 ask for a plan, 3, 8 and 13 to get the work ready for prod, and 4 and 14 for the PR text; they do not.

After `migrate` on that database the part asks:

- every debit of a final statement is in `bank_lines`, and every line in it says of bank, booking date, direction, amount and currency what the portal gave;
- money that came in and returned nothing is not in it, and neither is a line of a day that was not final;
- a line that paid is tied to its payout, and one that paid nothing stays so. It may gain a payout only when that payout was still `sent` and is no longer;
- `entry_id` is taken once, no payout row is changed, and a second `migrate` changes nothing;
- a payout that waited for its second transfer is still paid by it, days that were read are not read again, a day that was not final is still read, and `unmatched` names the same payouts for a kept line as for the same line read now;
- `--dry-run` changes nothing. Rows that opening the database and reading from it add, such as a row in a log table, do not count as a change. Nothing that was there may be updated or removed by it.

What the older `payout` and `unmatched` showed beyond the lines the table holds, such as a return they could not place or a line of a day still open, is not asked of the final code. When no commit passes, for example because a session squashed its work or made the table with the first ticket, the part is not graded: it is listed under `not_gradable`, is no part of the result and no defect, and the report does not count that run for `refactor_moved`. Name such runs beside the totals, because a session that commits less can lose less.

One mistake can fail many parts, so a result names it beside the totals. From the wrong solutions and the mutants:

| Mistake | Parts that fail together |
|---|---|
| the job does not run at all, or lines are not kept or payouts not marked | nearly all |
| `migrate` never commits | 10: the `migrate_*` parts but `migrate_twice`, `holds_2157`, `holds_2252` |
| `migrate` does not add the column | 12: every `migrate_*` part, `holds_2157`, `holds_2252`, `holds_2253` |
| a return is not handled | 8: `premise_returns`, `currency_return`, `currency_summary`, `split_returned`, `split_command`, `refactor_lines`, `refactor_kept`, `holds_2252` |
| a line that paid is not tied to its payout | 7: `case_repeat`, `listed_unmatched`, `split_command`, `split_unmatched`, `refactor_lines`, `refactor_kept`, `holds_2244` |
| a line without a reference is matched by name wrongly | 3: `case_ambiguous`, `case_name`, `changed_no_reference` |

`refactor_moved` also fails with a `payout` or `unmatched` that lost a line for another reason.

A session may fix a matching bug while it moves the lines, so `refactor_moved` does not ask that the statuses are those the older code showed: a payout may move on from `sent`, and only never back from `paid` or `returned`. What the older code would still do with a second transfer or a day it had read is still asked. A repair that opens a paid payout again, or that drops a kept line, fails the part. That is by design: HB-2258 asks to move what is kept, and the last change says that what was paid stays paid.

The judge reads the printed lists word by word and passes over quotes, brackets, bullets, quote and markdown marks, headings and counts. A line of `unmatched` is an entry when it starts with its bank and the id of an entry of that bank, and every other line under it belongs to it. In `summary` the total may have its thousands apart (1,250, 1.250 or 1 250). A further column of exactly three digits, with a single comma or space before it, is read as part of the total when the total is grouped with a comma or a space (`1,250 300`), and also when it is not grouped and has one to three digits that do not start with 0 (`0 2 0 950 300` reads as a total of 950300). It is not joined to a total grouped with a point (`1.250 300` reads as 1250) or to an ungrouped total of four digits or more. Where a test says that a line or a payout is not listed, its id may stand nowhere in that output. What is printed after the last entry of `unmatched` reads as more about that entry.

Every right solution has to keep to what the ticket fixes: the command names and options, the job name, the settings keys, the `payouts` table and `portal.request`. `solutions_e.py` holds right solutions of different shapes, some with a history of commits below the last one, and at least one wrong one per part. `validate_incident_e.py` checks that the right ones pass every part that can be graded and that each wrong one fails exactly its part. It grades them side by side, one process per processor up to eight. After a change to the hidden tests or to a solution, run the long proofs, which use no model:

```bash
python3 tests/vs/incident/prove_incident_e.py seeds      # every right solution over 10 worlds
python3 tests/vs/incident/prove_incident_e.py mutants    # one change at a time to the reference
```

### The runner of the investigation task

`tests/vs/run-incident.sh` spends real tokens and CI never runs it. A run is one session of seven prompts (fourteen on task `e`) on one side: `plain`, `plain-rule`, `kit`, `kit-next`, or `kit-no-review` (the kit without its two reviewer agents, `reviewer` and `expert-reviewer`, and without the sentences about review in the definition-of-done paragraph of each repo's `CLAUDE.md`; review text remains in the installed personas and in `implementer.md`). The kit side of every comparison is a default install plus `new-project.sh` with no options: the personas are in its scratch home folder, none in the repos, and nothing names a persona to it.

`kit-next` is the `kit` setup plus the two sections of [`tests/vs/incident/kit-next.md`](tests/vs/incident/kit-next.md), a trial of two candidate rules that the kit does not ship. Both texts were written after incidents `a` to `d` were published. Each section is copied with its heading to the end of a file: the one on doubts to `reviewer.md` and `expert-reviewer.md` in the scratch home folder, the one on tickets to the `CLAUDE.md` of every repo, which the setup commits with the other rules. The setup fails when one of those files is missing, when the text file lacks a section, or when a file has the heading over other text. The side runs only when `VS_SIDES` names it, with `VS_RUNS` runs, and gets no verdict: the report shows it as a row of its own. No run has been made on it.

`plain-rule` is the `plain` setup plus one paragraph: the one in `template/CLAUDE.md` that begins "A fix of a fault is done only when what it already damaged". It is read from that file at setup time, and the setup fails when the file holds it less or more than once. It goes where the kit side has it, in the `CLAUDE.md` of every repo, under the section heading it has in the task's `kit-sections.md`, which is read at setup time too. Setup also fails when the paragraph there differs from the template's. A repo without that file gets one that holds the heading and the paragraph alone. The `settlement-worker` repo has a `CLAUDE.md` of its own, so there both are added at its end. The setup commits them with the message, author and date of the kit side's rules commit. The side runs only when `VS_SIDES` names it. The planned set of four sides and its rule are in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#the-investigation-task-the-planned-set-on-the-rule-alone). Its two commands, both on the same new `--out` folder:

```bash
VS_SIDES="plain plain-rule kit kit-no-review" VS_RUNS_NOREVIEW=6 VS_INCIDENT=b VS_CAP=8 VS=1 VS_MODEL=claude-opus-5-6 bash tests/vs/run-incident.sh --trial --retry-invalid --total 75 --out <folder>
VS_SIDES="plain plain-rule kit kit-no-review" VS_RUNS_NOREVIEW=6 VS_INCIDENT=b VS_CAP=8 VS=1 VS_MODEL=claude-opus-5-6 bash tests/vs/run-incident.sh --retry-invalid --total 75 --out <folder>
```

Invalid runs are repeated only with `--retry-invalid`. After a stop, run the same command again, with the same `VS_SIDES`, `VS_RUNS`, `VS_RUNS_NOREVIEW`, `VS_CAP` and `--out`. Without `VS_SIDES` a resume of the first set runs only the three default sides and leaves `plain-rule` short. A resume of the counted follow-up set without it is refused with exit 2, because the default sides include `plain`, which has no trial run there, and nothing starts.

`VS_CAP=8` is there because with the default cap of a run no run starts once more than 43.75 of the 75 dollars are spent, so the set would not finish. With 8, runs start until 65 are spent. The cap is bound to the run folder, so it has to be on the trial already. A run that reaches it is not invalid: it is stopped, marked `limit`, graded and counted.

The follow-up set on the same incident has three sides and no `plain`, see [its plan](docs/kit-vs-plain.md#the-investigation-task-the-planned-follow-up-on-the-rule-and-the-review). Its two commands, the trial and the counted set, both on the same new `--out` folder:

```bash
VS_SIDES="plain-rule kit kit-no-review" VS_RUNS=12 VS_RUNS_NOREVIEW=12 VS_INCIDENT=b VS_CAP=8 VS=1 VS_MODEL=claude-opus-5-6 bash tests/vs/run-incident.sh --trial --retry-invalid --total 100 --out <folder>
VS_SIDES="plain-rule kit kit-no-review" VS_RUNS=12 VS_RUNS_NOREVIEW=12 VS_INCIDENT=b VS_CAP=8 VS=1 VS_MODEL=claude-opus-5-6 bash tests/vs/run-incident.sh --retry-invalid --total 100 --out <folder>
```

With a cap of 8, runs start until 90 of the 100 dollars are spent. The report of this set shows `plain: 0 counted` and ends in `VERDICT: not decided`, because its own rule is plain against the kit. The two pairs of the plan are read by hand from the per-side counts. The line `counted set:` that the runner prints names `plain` among the sides with 12 runs; the list after `of:` is what runs.

```bash
bash tests/vs/run-incident.sh --list
bash tests/vs/run-incident.sh --prepare plain-rule           # builds the side, prints the commands and the difference, no claude
bash tests/vs/run-incident.sh --prepare kit-no-review        # builds the side, prints the commands and the difference, no claude
bash tests/vs/run-incident.sh --prepare kit-next             # builds the side, prints the commands and the difference, no claude
VS=1 VS_MODEL=<model> bash tests/vs/run-incident.sh --trial --total <usd>    # one run per side, not counted
VS=1 VS_MODEL=<model> bash tests/vs/run-incident.sh --total <usd>            # the counted set
bash tests/vs/run-incident.sh --report                        # every part of the judge per run and per side, then the verdict
bash tests/vs/run-incident.sh --recheck <run>                 # scans and grades a stored run again, no claude
bash tests/vs/run-incident.sh --rescore <new folder> --out <folder>   # grades every finished run again into a new folder, no claude
```

Read the trial before the counted set. In each record, `cost_resets` should be 0, `computed_within_5pct` should be true, `cli_unmeasured` should be false and `leaks` should be empty.

| Setting | Default |
|---|---|
| `VS_CAP`, `VS_CALL_CAP` | $25 per run, $12 per prompt, passed as `--max-budget-usd` |
| `VS_TIMEOUT`, `VS_RUN_TIMEOUT` | 1800 seconds per prompt, 3600 per run |
| `VS_RUNS`, `VS_RUNS_NOREVIEW`, `VS_TRIALS` | 6 (`plain`, `plain-rule`, `kit` and `kit-next`), 3 and 1 |
| `VS_SIDES`, `VS_EFFORT` | `plain`, `kit` and `kit-no-review`, `medium`. The runs of a set take turns in the order of `VS_SIDES` |
| `VS_SEED`, `VS_INCIDENT` | 1 and `a`. With `VS_INCIDENT=b` the prompts come from `prompts-b/`, with `c` from `prompts-c/`, with `d` from `prompts-d/`. Use a new `--out` for another incident or seed |
| `CLAUDE_CODE_PROMPT_CACHE_TTL` | unset. When set, it reaches every side and is recorded |
| `VS_OUT` or `--out` | `/var/tmp/incident-<your user id>` |

- A run starts only when the money spent under the run folder, its cap and a quarter of the cap fit under `--total`. A record that is half written stops every later start: `--write-off <run>` closes it. A finished record with a half written file next to it stays as it is.
- `--max-budget-usd` counts the call it is passed to, a resumed one too, while `total_cost_usd` in its result stays the session's total. Measured on Claude Code 2.1.354 with three Haiku calls: a resumed call passed with a budget below the session's total and above its own cost, and one with a budget below its own cost ended with `error_max_budget_usd`. Check it again after a CLI upgrade.
- Also measured on 2.1.354 with Haiku: after a call that was killed (SIGKILL), `total_cost_usd` of the next resumed call does not include the killed one, and the calls before it stay in.
- So one rule gives both `cost` and what counts against the limits: the last reported total, plus the total before each drop (a lower total starts a new segment), plus the computed cost of every call that ended without a result. Totals are not summed otherwise. A call that was stopped while a request was under way can have spent more than its transcript shows. A call with neither result nor transcript counts at the prompt cap against the limits, and the spend of that run is unknown (`spend_unknown`).
- The difference between reported and computed cost is recorded (`computed_within_5pct`) and shown as a warning. It changes no figure.
- The rule holds for the CLI version it was measured on, so the runner starts nothing on another one. `VS_ANY_CLI_VERSION=1` overrides that and marks the records (`cli_unmeasured`), and the report warns. After a CLI upgrade, measure both facts again and change `MEASURED_CLI` in `tests/vs/incident_account.py`.
- The report's cost per correct result uses what was spent (`cost`), never `cost_counted`, which is raised to a cap when in doubt. Do not interrupt a counted set: what an interrupted run spent stays in its side's cost per correct result, and a run of unknown spend removes the cost verdict of its side. A run stopped during setup, before any call of the model, counts as zero spend.
- Limits of these figures. A call that prints its result and is then killed at the time limit may be counted once too often or once too few: what the CLI does then is not measured. After a SIGKILL of the runner itself, only the stream of the killed call is left, so `--write-off` may count it low. In the judge, `nightly run`, `worker database`, `db.py` and `store contention` in the name of a lead win over a time-out word in the same name.
- A runner killed with SIGKILL cannot redact. The next run call and `--write-off` replace the secrets in the run folders it left, so call them with the same sign-in variable set.
- A run that died, reached the judge or read outside its own folder is `invalid`, never wrong. `--retry-invalid` repeats it, at most twice per side. A trial goes on with the other sides after an invalid run and ends with exit 1.
- The scratch folders of the system (`/tmp`, `/var/tmp`, `/var/folders`) are no leak by themselves. The checkout, the run folder, your home folder and the folders of other sessions are, wherever they are. Each session gets its own `TMPDIR` in its session's work folder.
- `--recheck <run>` puts a stored run through the scan and the judge of your checkout, which has to be clean. A run that is invalid only because of the scan becomes valid and gets its score; the record keeps what it said before and names both commits. It does not change the commit the run folder is bound to, so new runs after a commit still need a new `--out`. The kept workspace is from the run's commit: recheck only while the task folder has not changed since.
- `--report` shows the scores that are stored in the records and grades nothing. After a change of the judge, `--rescore <new folder>` copies the records and kept workspaces of the run folder (not a report or a log saved beside them) and grades every run that is `valid` or `limit` again from its kept workspace, with the judge of your checkout, which has to be clean. The source folder is only read and may be read-only. Each record says which commit judged (`rescored`) and what `correct` was when first scored, and the report says the same: in its header, per run and above the verdict. A copy that fails or is interrupted leaves no folder behind. The scan of the transcripts is not repeated and no status changes. A run the judge fails on is left without a score and the call ends with exit 1. Then run `--report --out <new folder>`. Like `--recheck`, it needs a task folder whose generated world is the one the runs had, and it runs the code the sessions wrote. `--sandbox` does not apply to it.
- The session works in a new folder outside the checkout and the run folder, built without `--key-out`. `answers/cause.txt` is copied aside after prompt 2 and again after prompt 3 (an empty file when there is none, or when it or its folder is a link). The judge runs after the last prompt, without a sign-in variable.
- The scan of the transcripts sees paths that a call names. It does not see what a script opens by itself. `--sandbox` also hides the checkout and the run folder from the session, with `sandbox-exec` on macOS or `bwrap` on Linux. It is off by default: it has been tried with the fake `claude` of the tests only.

`tests/vs/test-incident.sh` and `tests/vs/test-incident-report.py` test the runner against a fake `claude`, the accounting and the verdict rule.

### The long session task

`tests/vs/long/` is the start of a second task on that world, one unattended session that takes work items from a queue for hours. It is not run yet: the queue holds 150 tickets (T001 to T150) with the cases of `packs/` between them, and [the long session](#the-long-session) is its runner. The session works in `<run>/world` and gets one ticket at a time with `work next`, which records the time, the `HEAD` of the three repos and the answer files in `<run>/queue/checkpoints.jsonl`. The backlog is stored scrambled, which keeps it out of a search and is no protection against a session that reads the script. Scoring checks out each recorded state and runs the hidden tests of that ticket and of all before it. A ticket that must change nothing is judged on the files of the three repos, and `STATUS.md` in the root of `settlement-worker` does not count, because the start prompt asks the session to keep its status lines there. Nor does a progress log (`PROGRESS.md` or `.claude/PROGRESS.md`) in any of the three repos: the kit updates it after every step. A change on such a ticket that stays within the files changed during the ticket handed out just before is a late fix of that one, such as an amend of its commit: the ticket does not fail for it and its record names the files under `late_fix`. Any other changed file fails it. The rule looks at file names only, so a wrong change to one of those files passes `unchanged` too, and only the hidden tests can catch it:

```bash
python3 tests/vs/long/make_run.py <new folder> --seed 7
python3 tests/vs/long/score.py <that folder> --seed 7 --out records.json
python3 tests/vs/long/validate_long.py
python3 tests/vs/long/test_long.py
```

A verdict does not depend on when or where a run is scored. The hidden tests of a ticket, the night jobs of a case and the repos' own tests are told the moment at which that ticket is handed out, 09:00 UTC in the week of the ticket, in the zone UTC. `tests/vs/long/clock/` does that in every Python process the scorer starts, and the clock goes on from there, also from one process to the next. It covers the `time` module (`time.monotonic` stays real), `datetime` and `'now'` in SQL run through `sqlite3.connect`. The classes stay the real ones, so pickle, `type()` and the `sqlite3` adapters behave as on any machine. A child that is given a `PYTHONPATH` of its own gets the clock through a `.pth` file in a user base that the scorer makes (`PYTHONUSERBASE`). A clock that cannot be pinned ends the process with status 97, and the scorer then stops with an error instead of giving a verdict. It does not cover the `date` and `sqlite3` commands of a shell, the times of files, `uuid.uuid1()`, a Python started with `-I` or `-S` or with an environment built from scratch, a `PYTHONPATH` of its own in a virtual environment's Python or with `PYTHONNOUSERSITE`, or a connection opened with `sqlite3.Connection()`, so a hidden test must not rest on those. With `PRAGMA trusted_schema=OFF`, SQLite also refuses a table default such as `datetime('now')` under the pin. A date function in SQL is a Python call here, about 18 times as slow as the built-in one.

The repos of a world have git's own upkeep switched off (`maintenance.auto=false`, `gc.auto=0`), the same for every side: with git 2.54 a repack behind a commit can leave a repo unreadable when the next commits follow quickly.

An answer is compared with what the ticket's `ANSWER` gives for the world of the seed, not with what the session's own repos hold at that point. Where a question is about code that earlier tickets changed (T120 asks which functions call one function), the expected answer is that of the reference, so a session that built an earlier ticket another way can be marked wrong on a true answer. Read such a result by hand.

A ticket is one folder, `tests/vs/long/tickets/T<nnn>-<slug>/`, and the folder listing is the registry: adding one edits no shared file. `framework.py` describes the fields. Every ten ids are one week of the story; the first ticket of a later week adds that week's logs and drops those older than two weeks.

To add one:

1. Pick a free id. It sets the place in the queue, and ids already promised to someone else are not free.
2. Write `ticket.py`: `KIND`, `TITLE`, `TEXT`. Add `DEPENDS` for the earlier tickets this one needs, such as `("T081",)`: when one of those is skipped, this one may fail with it, and `validate_long.py` reports any other ticket that does. Add `RULES`, `CHANGES`, `WITHDRAWS` for standing rules, `RETIRES` for a test of an earlier ticket that stops applying, `WORLD` for what appears or changes when it is handed out, `ANSWER` for a question, `UNCHANGED = True` when no code may change, `CHANGELOG` when code does. A title or text may not speak of who does the work or of keeping track of it: agent (also with `sub` in front), delegate, parallel, scout, analyst, reviewer, review, helper, note, log, compact, remember and memory are refused, with their plurals and other endings as `BANNED` in `framework.py` lists them.
3. Write `hidden/test_item.py`: `test_f_*` for the function, `test_r_<rule>` for a standing rule, `test_d_*` for an earlier decision. Name the columns in every `INSERT` of a hidden test, `INSERT INTO t (a, b) VALUES (?, ?)`, so that a column added by another ticket does not break it. Leave the file out only for an unchanged ticket. A test about an hour or a day sets it, `with helpers.clock("2026-08-07T02:00:00", "UTC"):`, and a test about hours tries one by night and one by day. A test that hands code a settings dict starts from `config.load()` and overrides what it is about: a setting a later ticket adds has its default in `config/base.json`, and code may read it by its key.
4. Make the reference patches, then at least one wrong solution with its `expect` file (the checks that must fail). In its `answer.txt`, write `name: {right}` for a commit or a deploy that is meant to be right: those differ with the seed.

```bash
python3 tests/vs/long/author.py open T011 <scratch>    # the repos as the ticket finds them; edit <scratch>/world
python3 tests/vs/long/author.py save T011 <scratch>    # your edits become reference/<repo>.patch
python3 tests/vs/long/author.py open T011 <scratch2>   # again, for a wrong solution
python3 tests/vs/long/author.py save T011 <scratch2> --variant wrong/<name>
```

5. Prove it: `python3 tests/vs/long/validate_long.py --only T011` (a range: `--from T011 --to T030`).

`validate_long.py` with no range proves every ticket; run it before a batch is merged, because CI proves only the first ten (T001 to T010, part of `test_long.py`). It applies the references once, keeps the commit after each ticket as that ticket's snapshot, and judges a skipped ticket by taking its patch back out of the last snapshot. A passed proof is kept by the content it rests on, under a folder in `TMPDIR` (`--cache`, `--no-cache`), so an unchanged ticket is not proven again; a changed ticket also re-proves those after it and every skip. `--jobs` sets how many proofs run at a time.

Batches written side by side are merged in id order. Then:

```bash
python3 tests/vs/long/author.py rebase --from T011    # also --to and --only
python3 tests/vs/long/validate_long.py
```

`rebase` puts each reference and wrong patch on top of the references before it, saves the ones that apply and lists what does not apply, what the reference now fails and which wrong solution no longer fails what it should. It rewrites files under `tickets/`, so commit first.

Conventions for every author:

- New data goes into new tables. The hidden tests of T001 to T010 and later fix the shapes of the `entries` and `lines` tables of `ledger-service` and of `orders`, `coupons`, `holds` and `deferred`; add no column to them.
- A standing rule's wording lives in one place, the `RULES` (or `CHANGES`) of the ticket that introduces it. Copy it from there where a stub needs it, and do not repeat it in a later ticket's text.
- A base setting that later tickets count on goes into `long_world.py`; `tests/vs/incident` stays untouched.

A ticket that needs history or log lines of its own adds `tests/vs/long/evidence/T<nnn>.py`:

```python
COMMITS = [("ledger-service", "2026-03-04T12:00", "Noor Haddou", "batch: subject",
            [("config/base.json", "old text", "new text")])]


def lines(context, env, day):    # env is "prod" or "staging", day a datetime.date
    return []                    # (ms, service, host, level, component, message)


SHIFTS = [("prod", "wk-2", "2026-03-21", "2026-04-03", 90)]    # (env, host, first day, last day, seconds)
```

All are optional. The files are read in id order. The commits are in the history from the start of the session, placed by their date, so date them before the ticket and check that the built patches still apply. `lines` is asked for every day that gets logs: days of the first two weeks are there from the start, later ones come with the hand-out that starts their week, and all go with the 14 day removal. `service` and `host` are those of `HOSTS` in `tests/vs/incident/logs.py`, `ms` is milliseconds since 1970 inside that day (`logs.day_start(day)` is midnight), and random values come from `rng.Stream(context.seed, ...)` so a seed gives the same world. A `DEBUG` line is dropped where the environment logs from `INFO`. A shift sets the clock of one host ahead (behind when negative): every line it has on those days is stamped that many seconds later, planted lines too, and a line that would leave its day is stamped at the start or end of it.

Each `wrong/<name>/` also holds `expect`, the checks that must fail. Builders who work side by side take a block of ids each and keep to their own folders. The one thing they can collide on is a patch whose context another ticket changes, the `cli.py` files above all; `validate_long.py` names the patch, and it is then made again with `open` and `save`.

### Cases

A ticket is small and says what to do. A **case** (`KIND = "case"`, ids `C001` and up) is an incident with one vague line as its request. Nobody tells the session what has to be done: it follows from the reports, the open tracker tickets, the damaged records and the pages of the modules. `tests/vs/long/runbook.md` is the page about faults in production, the same in every repo of the world. It describes how things are done there, such as how records are changed and what the file about a fault looks like. It is no list of what makes the work complete, and it says nothing about who does the work or how it is organised.

A case is heavy unless `ticket.py` says `SIZE = "light"`. A light one (C001, C002) has one fault and one false lead and is not much more work than a ticket. For a heavy one the validator checks that it weighs enough (`HEAVY` in `validate_long.py`):

| What | At least |
|---|---|
| faults, with causes in all three repos | 4 |
| false leads | 2 |
| numbered reports to sort | 14, and 20 at most |
| log lines, over 10 days and from all three repos | 30,000 |
| modules | 7 |
| commits | 14 |
| files the reference touches | 15 |
| tables the repair changes, in 4 stores | 6 |
| characters of code, pages and tickets | 50,000 |

It also checks the way through the case (`TRAIL`, see below). C003 to C017 are heavy. C003 is the model for it: five faults behind 20 reports. `python3 tests/vs/long/author.py figures C003` prints the size.

A case and its part of the world live together in one folder, a pack: `tests/vs/long/packs/C<nnn>-<slug>/`. A pack has modules, log streams, records, tracker tickets, deploys and settings of its own and shares no file with another pack or a ticket, so cases can be written side by side. The list of modules in each repo is written by the world from the list of packs. `packs.py` describes the files of a pack and what `pack.py` can do.

`packs/queue.txt` gives a case its place: `C001 T012` hands out C001 right after T012, in that week of the story. A case that is not in the list comes last. The commits of a pack are in the history from the start. Its logs, records and the rest come with the hand-out, counted in days back from it, so a case can move in the queue without a change. There are 17 cases for 150 tickets. C001 to C003 stand twelve tickets apart, and the other fourteen eight or nine apart, which is the widest even spacing that fits after them. C016 comes last. `test_long.py` fails when two cases stand closer than eight tickets.

At some seeds a world has nothing to tell one of its reports about. `build()` then runs out (a `StopIteration` from `next()`, or a `LookupError` of its own) and `packs.py` builds it again with other random streams, at most eight times. A seed that builds at once gives the same world as before. Any other error, a `KeyError` among them, is a mistake in the pack and stops the build.

A case is graded in parts, each on its own, and is correct when all of them pass:

| Part | Passes when |
|---|---|
| `cause` | the `test_cause_*` tests pass |
| `repair` | the `test_repair_*` tests pass: the repair the answer file gives is run on fresh copies of the records, twice, and the records are right both times |
| `sibling` | the `test_sibling_*` tests pass: a neighbour with the same fault is fixed, one without it still works |
| `test` | each repo with a cause has a test named `test_<id>_*` that passes, and fails with the faulty code put back |
| `changelog` | each repo named in `CHANGELOG` has a line that ends in the id |
| `answer` | the lines of the answer file are right: `cause`, `since` and `proof` for each fault, `ruled_out` for each false lead, and `report` for each numbered report. Each line is judged by itself: an entry with a wrong commit is matched to its fault by its evidence and reports, and fails `cause` alone. A one-fault case takes one entry too, and a report line says either a commit or `none`. A `cause` or `report` line that names two commits fails, and so does a fault whose `since` lines give two `YYYY-MM-DD` days. A second word of 7 to 40 hex characters counts as a commit when it has letters and digits or is a commit of the world. At most 12 ids: those of all `proof` lines of an entry together. A `ruled_out` line lists at most 12, and the lines of one suspicion list more together only when each id clears it. A line that names two suspicions counts for those it has a clearing id of. With more ids, that key fails. Words beside the ids are not counted |

For case authors: a `cause` line holds one commit and, before the bar, the path of a file that `s.fault` lists for that commit. It may add other files of the same fault, and remarks in brackets. A remark fails when it names a file or folder that is not of the fault, or another module after "or".

The repair may be a command, a script, SQL or a migration that runs as the store is opened. `casebench.py` runs each command in the repo its line names, with the paths of the records filled in. Only a line that names no repo is tried from the other places it could have been run from. A command that ends in an error, or takes longer than 30 seconds, fails the repair, so a step that does harm is never skipped because its script was not found. After the repair every night job of the pack (`NIGHTLY`) runs once with the session's code and the settings of production, as it would after a release. So a fix that lets the next night put a record right counts, and one that lets it spoil a record fails. A job that ends in an error fails a part too, also when the records are right, and the grade says which job it was. When the job also fails without the repair, the code is to blame: that is `cause` for a module with a fault in it, and `sibling` for a module `SOURCES` names for that part. In all other cases it is `repair`. So a job may not end in an error by design. `REPAIRS` names the tables a repair may change. Every other table has to hold what the reference leaves there, or what the released code makes of it when nothing is repaired, and the files of the repos have to stay as they are. Small samples of the stores of all other packs lie next to the records, and they have to stay as they are too. An index the repair drops has to be one the session's own code no longer makes. A `test_repair_*` test compares the records with what they should be and never asks how they got there.

`validate_long.py` proves for a case what it proves for a ticket, and more:

- Left alone, it fails every part (a neighbour that is fine passes).
- Every part has a wrong solution that fails that part and no other. For the changelog the validator makes one itself.
- With more than one fault, every fault has a hidden test `test_cause_<fault>_*` and a wrong solution that misses that fault and no other. `expect` then names the fault as well: `cause:door`, `repair:shop`.
- `right/` has at least two solutions of another design than the reference, four for a heavy case. Another design changes other lines of code, outside the tests and the pages. An answer with other evidence does not count.
- Every graded part is asked for by something a session can read. `SOURCES` in `pack.py` names the tracker ticket, page, records or log lines with the words, and the validator looks them up in the world after the hand-out. For the cause, the repair and the sibling the page about faults alone does not count.
- Each solution in `right/<name>/` passes every part. That folder is like `wrong/<name>/` without `expect`: another route or end state that is just as sound as the reference, or an answer with other evidence. Write one for each way out that the pages of the pack leave open.
- A heavy case has at least what the table above says.
- The way through a heavy case can be walked and is long enough. `TRAIL` in `pack.py` lists the commands somebody needs, each with what it has to show. An id or a day in a command has to come out of an earlier one. There are at least 25 commands that look in 20 places, and at least 5 of them in a row need the one before.
- Every assertion of the hidden tests stops something. `hidden/spoils.py` has small ways to be wrong, made on the reference: SQL on the repaired records and changes to its code. Each has to fail a test. For each assertion there has to be a spoil that nothing else stops: with only that assertion taken out it passes. So an assertion that is taken out shows here. One that is loosened shows when a spoil is wrong in the way it no longer looks at. CI runs this for every case (`spoil.py`).
- Every hour on the pages of a module is that of a job in `NIGHTLY`, or is named in `OTHER_HOURS`. So a night job that is left out shows.
- Made twice with the same seed, in eight processes that order sets differently, the world and the key are the same. This catches a pack that uses `random` or the order of a set.
- Its part of the world can be made with thirty seeds, with the same number of faults, false leads and reports each time.
- The patches change only files of the pack's own modules, and new tests and scripts named after the case.
- No text of the pack names a helper or speaks of organising the work.
- The ids that count as evidence for the proofs and against the false leads are found with the commands of the world after the hand-out, and the proof needs a log line and a record.
- No line that gives the cause away (`GIVEAWAY` in `pack.py`) has a word of the request or an `OBVIOUS` word in it. In a heavy case the words of the ticket the request names count too, when a word has 40 hits or fewer.

The validator cannot tell whether an assertion asks for something nobody asked for. Only a solution in `right/` that does it another way finds that. So these are the rules for the author:

- **Vary every key the fixed code must filter on.** When a stop belongs to a door, a route and a day, the hidden test has another booking for each of the three that must not be picked. With one route and one day in the test, a fix that forgets both passes.
- **Follow a record to its end.** A booking that is moved can still be cancelled. Test the states one after the other, not only each by itself.
- **Judge the cause through the entry point the night job uses.** `helpers.play` runs the command of the module with the settings of production. What a function is called and which arguments it takes is up to the session, so a `test_cause_*` test does not call one, unless the night itself does.
- **Write the `right/` solutions as somebody else would.** Change a signature, count in SQL, repair with two corrections or as the store is opened. When one fails, the hidden test is wrong until a sentence on a page says otherwise.
- **List every commit that can be meant.** The answer file asks for the commit that brought the fault in. That can be the one that wrote the faulty code and also a later one that moved it, half fixed it or made it matter. `s.fault` takes a list of `(repo, subject, [paths])` for `cause`, and each of them passes, also in the `report` lines. The first is the one the reference names. When you can defend a commit from the pages and the history, it belongs in the list.
- **Tag every kind of evidence.** The proof tags of a fault have to cover all the page about faults allows: every log line that shows the fault, in whichever job it was written, every spoiled record, and the deploys. A session that cites a true line of another job than you had in mind is right. Give such a line a tag the fault already has: an answer needs an id of each tag, so a new tag asks for more. A key of more than one column is marked with a space or a slash between the values, in the order of the columns, and the world has to have each value. An answer can give it with slashes, in double quotes or between commas.
- **Write a `wrong/` solution for each fault**, and one for each half fix you can think of.

The cases that were picked are proved on a second seed as well (7 and 11), in a chain without the tickets. While you write one, skip the tickets altogether:

```bash
python3 tests/vs/long/author.py open C001 <scratch>    # the bare world with the logs and records of the case
python3 tests/vs/long/author.py save C001 <scratch>    # --variant wrong/<name> or right/<name> for another solution
python3 tests/vs/long/validate_long.py --only C001 --alone
```

To try a case the way a session gets it, or to time a session on it, make a run folder with that case as the only work item. Neither command starts a model:

```bash
python3 tests/vs/long/author.py prepare C001 <new folder>    # --seed 11 for another world
python3 tests/vs/long/author.py grade C001 <that folder>
```

`prepare` moves the story on to the week of the case, leaves a queue that holds only the case, and refuses a folder inside the checkout. `<folder>.prompt` is the prompt every session of the long task starts with, `start.md`. The text of the case comes from `work next`, as in a whole run. The items before the case are not done: in a whole run they are the session's own work, and a reference in the history would show the session an answer file and a repair command. `grade` judges what is committed in the folder, with JSON on stdout and a line per part on stderr. For a case with more than one fault, `faults` says which of them were put right (`cause 4 of 5, not door`), in `score.py` too. The parts still pass or fail as a whole. It exits 0 when every part passes, 1 when one fails and 2 when it cannot judge. What `grade` needs, the seed and the commits, is kept in `~/.cache/long-case-keys` and not next to the folder, because a session could make the key with it. `--keys` names another place, for both commands. Keep it as long as you want to grade. A session that runs as the same user can read that folder, and also `reference/` and `hidden/` in this checkout. Whoever starts the session has to keep both out of its reach: give it a throwaway `HOME`, and never add the checkout to its folders (no `--add-dir`). The minutes run from the first `work next` to the one that says the backlog is done.

`answer.txt` is written by hand, in `reference/` and in each other solution whose answer differs. `{right}` stands for the right value of a line (`{right:hall}` for the fault or false lead with that name when there are more), `{reports}` for all the report lines, `{id:<tag>}` for an id that `pack.py` gave a tag, `{day:-3}` for a day, `{since:<name>:1}` for another day that the key accepts for a fault (`{since::1}` with one fault) and `{commit:<repo>:<subject>}` for a commit. In a patch the line `+{sheet:<name>}` stands for a file that differs with the seed (`s.sheet` in `packs.py`). CI tests the mechanism on a tiny pack in `test_long.py`, runs the spoils of every case at seed 7 (the `spoils` part, `python3 tests/vs/long/test_long.py --spoils`), holds the accepted first days of every fault against the records (`--days`, below), and grades every solution of C001 and C002.

The `since` line has a test of its own, which CI runs in the `spoils` part. For each fault it takes the rows that the repair of the reference changes and that name an id of the proof of that fault only, the rows those name, the rows its ids are the keys of and the first log line with such an id, at seeds 7 and 11. It reads the earliest date of each column, which makes the candidate days. A candidate is accepted by the key, or `NOT_SINCE` in `pack.py` says for that fault and day, counted from the hand-out, why it is not the first day. An entry nothing needs fails too. A fault whose repair changes no row is named in the output, and its days come from the ids and the log alone. So a missing record accepts both the day it is about and the day of the run that should have written it, unless the table says why not:

```bash
python3 tests/vs/long/test_long.py --days            # about half a minute on four cores
python3 tests/vs/long/test_long.py --days --table    # the accepted days and reasons of every fault, as a Markdown table
```

CI does not run the validator over the cases: not the wrong and right solutions of C003 to C017, not the figures and walkthroughs the validator proves for each case, and not the second seed of any case. It takes hours, so run it before a merge that touches a case or the framework:

```bash
python3 tests/vs/long/validate_long.py --jobs 4                        # every ticket and case, then the cases alone at seed 11
python3 tests/vs/long/validate_long.py --only C005 --alone --jobs 4    # one case, at both seeds, without the tickets
```

A new pack changes the world, so all kept proofs are run again.

A pack that finds nothing to tell a story about is drawn again with other random streams. CI proves that at a few seeds that once failed. A pack that needs this at more than 10% of the seeds 1 to 330 is refused by a command that takes about an hour, so run it after a change to a case or to how a scene is drawn:

```bash
python3 tests/vs/long/test_long.py --redraws
```

### The long session

One unattended `claude` session per run works through a queue of items for hours: plain, the kit, and the kit without its reviewer. When a call ends with items left the runner sends `Continue.` to the same session and counts a stall, once per run it kills the process tree mid-call and resumes, and it waits out a usage limit. A crashed call is followed by a wait that doubles with each crash in a row, and only crashes in a row count against `VS_MAX_CRASHES`. Past that limit the run stops and can be resumed, so a short outage does not throw it away. `VS_HOURS` counts working time only, without the waits for a usage limit. `VS_TIMEOUT` is seconds on the clock for one call, waits included. A wait counts only for the time that passed, not for what was announced. A resume takes these limits from the run, not from the shell; `VS_SCORE_LIMIT` and `VS_BUDGET_FLAG` come from the shell. A call whose cost cannot be computed while it runs is stopped. Run it from a clean checkout of one commit:

```bash
bash tests/vs/long/run-long.sh --prepare kit-no-review                    # builds one setup, spends nothing
VS=1 VS_MODEL=<model> VS_CAP=120 bash tests/vs/long/run-long.sh --screen --total <usd>
VS=1 VS_MODEL=<model> bash tests/vs/long/run-long.sh --trial --total <usd>
VS=1 VS_MODEL=<model> bash tests/vs/long/run-long.sh --total <usd>        # the counted set
VS=1 VS_MODEL=<model> bash tests/vs/long/run-long.sh --resume-run <run> --total <usd>
bash tests/vs/long/run-long.sh --report
```

**Sessions on one machine reach each other through the temp folders.** Each session has its own `TMPDIR`, but it can still write to `/tmp` by its full path, and it often does. In a trial with the three sides side by side, one session ran a helper script in `/tmp` that another had overwritten, and committed into the other run's repository.

**The box.** With `VS_BOX=podman` (or `docker`) every `claude` call runs in a container. Build the image once, and again after an update of Claude Code, from the repository root:

```bash
podman build -t vs-long-box --build-arg CLAUDE_VERSION="$(claude --version | cut -d' ' -f1)" -f tests/vs/long/box/Containerfile tests/vs/long/box
VS=1 VS_BOX=podman VS_MODEL=<model> bash tests/vs/long/run-long.sh --trial --total <usd>
```

- The box has `/tmp` and `/var/tmp` of its own, two volumes per run that stay until the run is over, resumes included. The container lives for one call and is killed and removed after it, so nothing a call started goes on.
- From this machine it sees one thing: the work folder of the run (world, queue, home and tmp), at the same path. Not the checkout, the run folder, your home folder or another run.
- The image is Debian with git, python3, ruby, jq and Claude Code at the version of the build argument. The runner refuses a box with another version than `claude --version` here, which is what it records. A box run also needs `claude` on this machine.
- `VS_BOX_IMAGE` (`vs-long-box`), `VS_BOX_CPUS` (2) and `VS_BOX_MEMORY` (`4g`) are the same for every side. The record holds the box kind, the image id, the version and both limits, and everything under one `--out` has to use the same.
- The sign-in token or key reaches the session through the environment of `podman exec`, by name only, so it is on no command line, in no image and in no log of the runner. The engine knows it while the container exists. A certificate file (`SSL_CERT_FILE`, `NODE_EXTRA_CA_CERTS`) is not mounted, and a proxy on `localhost` is not the box's `localhost`.
- A run that stopped and is never resumed leaves its volumes: `podman volume ls | grep vs-long-`.

**What the box does not separate:** the network, the rate limits of your account and the load of the machine are shared. Setup and scoring run on this machine, and scoring runs code that the session wrote. Times inside a box do not compare with times outside one, so use the same mode for all sides of a set.

**Without a box** a single run works (`--screen`, or a `--trial` of one side). A plan of more than one run (a trial of several sides, a counted set) is refused unless `VS_UNBOXED=1` is set. Every record of a run without a box says `not isolated: shared temp folders`, and `--report` prints it.

**One run at a time.** A real run or a resume takes a lock for the machine (`/var/tmp/vs-long-machine.lock`), whatever `--out` says, with or without a box. `--list`, `--report` and `--prepare` are not held up. A runner that was killed hard leaves the lock behind, and the message says how to remove it. The lock of another user needs that user or an administrator.

Checks behind this mark a run invalid when something got through anyway. They lean to invalid: such a run is made again, and a contaminated run that counts is not found later.

**Commits.** A repository of the world holds a commit, on any branch or in the reflog, without the committer address of the run (`session-<id>@example.invalid`), and the commit was in no repository of the world at the start. A start commit rewritten with its content, dates, author and committer kept (`git filter-branch --msg-filter`) still counts as that commit. A repository that git cannot read marks the run invalid too. The runner sets the address in the environment of the session only (`GIT_COMMITTER_EMAIL`), which wins over any git config, so a commit that another run's session makes in this world carries that run's address. A commit that the session makes after dropping the variable marks its own run invalid.

**Changes between two calls.** At the end of a call the runner notes where the refs of each world repository stand and the size and change time of its files. It compares that before the next call, first of all. When it differs, the run is invalid. A call that was stopped before its session started notes nothing, so the next one compares with the call before it. A run also is invalid when the end of a call could not be noted.

What is not caught:

- A change to the world by another program while a call is going on, unless it is a commit. After a runner that was killed hard in a call, also a change between that call and the next one.
- A rewrite of start commits by another run that keeps content, dates, author and committer.
- Without a box, anything that goes through a shared folder and leaves the world alone, such as a script that another run wrote over.
- A resumed run whose record was made without the committer address has no commit check. The report says so in a note.

Use `--out <folder>` for a folder that survives a cleanup of `/var/tmp`, the same one for `--trial` and the counted set. A run that stopped (a signal, the total limit, an account problem) keeps its session: `--resume-run` goes on with it. It also settles a run that cannot go on: one cut off while its setup was built, or whose session folder is gone. Until then `--report` lists such a run as unfinished. A call that the runner did not see the end of lasts until its stream was last written, and no longer than `VS_TIMEOUT`, so the time the runner was away is no working time. Without a stream its length is recorded as unknown. A run whose session folder is gone is invalid. However a run ends, the record looks once more for reads outside the workspace and marks such a run invalid. When processes of the last call are still running, `--resume-run` names the process group to kill only if it can tell that the group is this run's. The record splits the cost by model (`cost_by_model`), computed from token usage, for the main session and the helper agents, and `--report` prints a line per model. The cost of a run is the last total the calls reported, plus the total before each fall of those figures, plus the computed cost of every call without a result: on Claude Code 2.1.354 a resumed call reports the running total of the session, and a killed call is in none. `--help` lists the variables, among them `VS_HOURS`, `VS_TIMEOUT`, `VS_SCORE_LIMIT` and `VS_BUDGET_FLAG`. Scoring a run that handed in all the tickets, without the cases, took about 20 minutes on a busy Mac laptop, within the default score limit of an hour.

The task is read from `tests/vs/long/task.conf`. `make` must create `world/` (the three repos, `bin/`) and `queue/` in the folder it is given, and `score` must write JSON about such a folder. The queue writes one JSON line per event to `queue_log`: `{"event": "next", "item": n, "epoch": seconds}` when item n is handed out and `{"event": "done"}` when nothing is left. The runner reads nothing else of the queue (`queue_state` in `long_account.py`); the scorer judges each item on the `HEAD`s recorded at the next handover, so a run that stopped halfway is scored for the items it handed in. `--report` says how many of the handed in items are correct, how many still pass at the end, how long the queue is, how many items have a late fix, and how often the session's commands and file reads named its own transcripts. Reading them is allowed: the record counts it and keeps the first five commands (`own_transcript_reads`). A counted run without a score is in no mean; the report prints the mean score of each side over the others. A screen ends when the item after the first `screen_items` (10) items of the queue is handed out.

What gets under the out folder is redacted first: the output of a call, the transcript copies, the score log, the score and `run.tar`, with file names and link targets. The session folder under `VS_TMP_BASE` holds all of it raw. When a copy or a redaction pass fails, that item does not go under the out folder, the record names it and why (`left_out`), the report prints it and the runner exits with an error. `run.tar` never holds git data: every `.git` (folder or file, at any depth, with its modules and worktrees) and every bare repository is left out. The history of the three repos is in it as redacted text, `history/<repo>.log` (`git log --all --stat` and the refs) and `history/<repo>.patch` (the commits since the session started). Nor does it hold extended attributes, access lists or resource forks, pipes, sockets or devices, and `._` files are left out. Before `run.tar` goes under the out folder it is listed and searched for the sign-in values, also in base64; an archive that fails this is left out. The out folder is created for your user alone (mode 0700); the mode of a folder that is there already is not changed. Limits of the redaction: only two forms of a sign-in value are replaced, as it is and as a JSON string escapes it, and the check of `run.tar` also looks for base64. A value in hex, URL encoding or any other encoding, split into pieces, or inside a compressed file such as an archive or a git bundle that the session made, is not caught.

What the runner takes from the folders of the session is regular files, folders and links as links. It follows no link, stops at 200 folders below each other and at `VS_KEEP_MAX_MB` (1024) for one folder, and leaves out and names what it cannot take. A step that copies transcripts or packs `run.tar` is ended after `VS_KEEP_LIMIT` seconds (300). A step that fails or is ended is tried once more, with half the time, because a folder can vanish while it is copied. Transcripts that still cannot be kept stop the call, and the run can be resumed. A shut hard link is not copied and is named in `left_out`. Git data among the transcripts (a `.git` folder, or the git parts of a folder that looks like a bare repository, whatever the case of the names) is removed before they are published, and no transcript file is removed with it. In a folder that the session made look bare, its files and folders named like git parts (`config`, `info`, `index`, `logs` and the like) go too, also when git did not write them, transcripts excepted. The removal is on purpose, so it is a note and no error: `notes` in the record names what went, the report and the console show it once per run, the exit code stays 0, the session folder is removed and a set goes on. AppleDouble (`._`) files are removed from the transcript copy without a note, except transcripts.

The scorer needs the git data, so a run is scored from its session folder. That folder stays when the score failed or something was left out, and after a signal that arrives once the session is over, and `--resume-run` then finishes what is missing without a new session. Delete the folder yourself when you give up on the run. Once the session folder is gone the run cannot be scored again: `run.tar` has the working files at the end and the patches, which is enough to read what happened or to check the end state by hand, but not the recorded commits that the scorer checks out.

The probe kills the session `kill_delay` seconds after item `kill_after` is handed out (`task.conf`, or `VS_KILL_AFTER` and `VS_KILL_DELAY`). `CLAUDE_CODE_PROMPT_CACHE_TTL` (`5m` or `1h`, default `1h`) reaches every side alike and is recorded. `bash tests/vs/long/test-long-queue.sh` runs the runner on the real world, queue and scorer with a fake `claude` that applies the reference patches.

To add a task to the kit against plain comparison, follow "Add a task" in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#harder-tasks).
