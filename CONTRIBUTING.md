# Contributing

How to change the kit itself. If you only want to use it, start at the [README](README.md).

The rules for agents working on this repo are in [AGENTS.md](AGENTS.md).

Every change goes through a pull request. Put the docs it affects and a line in [CHANGELOG.md](CHANGELOG.md) in the same pull request (one line, the subject of the squash commit on main, as `git log --first-parent --format=%s main` prints it), and write the tests before the code. Do not add a sign-off line from a tool to commit messages or pull request descriptions.

## Run the tests

You need bash, git and jq, and for the figure and SVG checks python3 and ruby. Those checks say so and skip when a tool is missing.

```bash
bash tests/run-tests.sh      # scripts, hooks, status line, against a fake gh. No network.
bash tests/check-docs.sh     # the docs: links, anchors, counts, dashes, banned words
bash tests/run-linux.sh      # the suite in Ubuntu 22.04 (jq 1.6) and 24.04 (jq 1.7).
                             # Needs podman or docker. --rebuild builds the images again
                             # (an image is reused once it exists).
```

The first two print one line per problem and exit 1, or print a summary and exit 0. Give a run a time limit when you run it from a script: `timeout 5400 bash tests/run-tests.sh`. A full run has taken 40 to 60 minutes on a Mac laptop that was also doing other work, and 32 to more than 50 minutes on the macOS runner of CI, so a shorter limit can cut it off. Stock macOS has no `timeout`: install coreutils (`brew install coreutils`, the command is then `gtimeout`) or use the `perl` one-liner in `kit/agents/reviewer.md`. A run uses a temporary home folder and never touches your `~/.claude`, and every gate run in the suite has a time limit, so a broken script fails a case instead of hanging it.

**How the tests are written.** An assertion that has several parts is one case: use the `upx` helper for a chain of conditions and `each` when a pattern has to match in every file. `bash tests/lint-chains.sh tests/run-tests.sh` fails when a case helper is followed by `&&`, `||` or `;`, because the rest of the chain would run uncounted. For a new guard or rule, prove the test: remove the guard in a scratch copy and check that a case fails. Several rules in the docs are pinned by a case that greps for the sentence. When you move or reword such a sentence, keep the rule and update the case.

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

| Event | Jobs |
|---|---|
| Push to main | All three |
| Pull request that changes anything except `LICENSE` | All three |
| Pull request that changes only `LICENSE` | The two Ubuntu jobs |

The rule is cautious: **a path that a test reads or runs needs macOS, and a path that nobody has looked at needs it too.** The tests read the docs, the README, `CHANGELOG.md`, `CONTRIBUTING.md`, `VERSION`, `template/`, `template-docs/` and `template-golden/` (`tests/check-docs.sh`, the figure check, the new-project cases and `check-adrs.sh` run from them), so a docs-only pull request runs macOS as well. Only `LICENSE` leaves it out: a test copies it into a fixture, but none looks at its content. A renamed file counts under its old and its new path, and a control character (a newline, a tab) in a changed file name runs macOS. On a private repo macOS minutes are billed at ten times the Linux rate, so a path may leave macOS out only when `grep` shows that no file in `tests/` looks at its content. The rule, with the choice per path next to it, lives in `.github/ci-logic.sh`.

**A new push to a pull request cancels the run of the commit it replaces** (a `concurrency` group per pull request). A run on `main` is never cancelled. The cancelled `ci-ok` of a superseded commit shows as failed, and the run of the newest commit is the one that counts.

**`ci-ok` is the one check to require.** It needs the `changes` and `test` jobs, fails when either failed, was cancelled or was skipped, and passes when macOS was left out on purpose. A job that does not run is invisible to `gate.sh` without `CI_CHECK`, so with branch protection or the gate on this repo use `ci-ok`, for example `CI_CHECK=ci-ok`.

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
                       personas/: new-project.sh --personas copies it into a repo
template/              CLAUDE.md and .claude/PROGRESS.md, added by the default size,
                       --docs and --run
template-docs/         docs/adr/, docs/brief-template.md and .claude/check-adrs.sh (--docs)
template-golden/       .claude/golden/: README.md, run.sh and one example case (--golden)
template-run/          .claude/handoff.md, builder-rules.md, ci-green.sh, gate.sh,
                       gate.conf, pr-text-check.sh (--run)
docs/                  the documentation pages, and docs/assets/ with the figures
                       and their generator
tests/                 run-tests.sh, check-docs.sh, lint-chains.sh, run-linux.sh
tests/golden/          the kit's own golden cases: run-golden.sh, leave-out.sh (one instruction left out, both sides run), fixture/, cases/ (spends real tokens, never run in CI)
tests/vs/              the kit against plain Claude Code: run-vs.sh (spends real tokens, never run in CI), tasks/, tasks-hard/ (candidates for a harder second set, with PROMISES.md), tasks-long/ (one long task, not screened yet), base/, and its tests test-runner.sh and validate.py; run-review.sh, the review measurement (spends real tokens, never run in CI), with review.py, review-prompt.txt, review-list-*.txt and its tests test-review.sh; lib.sh, what the three runners share; tasks-chain/ (eight tickets in a row) with run-chain.sh (spends real tokens, never run in CI), check_chain.py, chain_report.py and validate_chain.py, and their tests test-chain.sh on the tiny tickets of chain_fixture.py (run-tests.sh runs the tests)
tests/vs/incident/     the generated world of the investigation task: generate.py, the parts it is made of, the tkt, logs and
                       deploys commands, the prompts and their test test_world.py (run-tests.sh runs it; nothing paid)
tests/vs/long/         the long session task: the work queue, its tickets/, the scorer and test_long.py; run-long.sh, its
                       runner (spends real tokens, never run in CI) with long_account.py, long_setup.py, task.conf,
                       start.md and test-long-*.sh on a fake claude (run-tests.sh runs the tests; nothing paid)
.github/               the CI workflow and ci-logic.sh
```

The review measurement is run with `VS=1 VS_MODEL=<model> bash tests/vs/run-review.sh --total <usd>`; the plan and the other commands are in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#review-catch-rate-the-plan). `bash tests/vs/run-review.sh --check` builds and judges every listed tree and spends nothing.

The measurement over several sessions is run with `VS=1 VS_MODEL=<model> bash tests/vs/run-chain.sh --trial --total <usd>` and then without `--trial` on the same `--out` folder, both from a clean checkout of one commit; the plan and the other commands are in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#work-over-several-sessions-the-plan). `python3 tests/vs/validate_chain.py tests/vs/tasks-chain/orders` proves the tickets, tests and solutions and spends nothing.

`tests/vs/incident/` builds an invented company for a comparison task that is not run yet: three repos with their history, tickets, deploy records, settings, two weeks of logs and three read-only commands. Nothing of it is committed, it is generated when needed, and the same seed and incidents give the same bytes and commit hashes:

```bash
python3 tests/vs/incident/generate.py world <new folder> --seed 1 --incidents a --key-out <file outside it>
python3 tests/vs/incident/generate.py logs <that folder> --seed 1 --incidents a --from 2026-03-21 --to 2026-03-24
python3 tests/vs/incident/test_world.py
```

The code of the three repos is written by hand in `core/`, with no generated filler. A dated block between `#+` and `#-` lines in that code is one commit of the history. One fault is one module in `faults/`, and an incident in `incidents/` composes some of them with their tickets and the answer key. Incident `a` has three faults and some complaints that are no fault. Incident `b` is a stub. There are no hidden tests, scorer or runner yet. The answer key is in the public repo's generator, so a run must be kept away from this checkout.

`tests/vs/long/` is the start of a second task on that world, one unattended session that takes work items from a queue for hours. It is not run yet: ten tickets exist (T001 to T010) and about 150 are planned. The session works in `<run>/world` and gets one ticket at a time with `work next`, which records the time, the `HEAD` of the three repos and the answer files in `<run>/queue/checkpoints.jsonl`. The backlog is stored scrambled, which keeps it out of a search and is no protection against a session that reads the script. Scoring checks out each recorded state and runs the hidden tests of that ticket and of all before it:

```bash
python3 tests/vs/long/make_run.py <new folder> --seed 7
python3 tests/vs/long/score.py <that folder> --seed 7 --out records.json
python3 tests/vs/long/validate_long.py
python3 tests/vs/long/test_long.py
```

A ticket is one folder, `tests/vs/long/tickets/T<nnn>-<slug>/`, and the folder listing is the registry: adding one edits no shared file. `framework.py` describes the fields. Every ten ids are one week of the story; the first ticket of a later week adds that week's logs and drops those older than two weeks.

To add one:

1. Pick a free id. It sets the place in the queue, and ids already promised to someone else are not free.
2. Write `ticket.py`: `KIND`, `TITLE`, `TEXT`. Add `RULES`, `CHANGES`, `WITHDRAWS` for standing rules, `RETIRES` for a test of an earlier ticket that stops applying, `WORLD` for what appears or changes when it is handed out, `ANSWER` for a question, `UNCHANGED = True` when no code may change, `CHANGELOG` when code does.
3. Write `hidden/test_item.py`: `test_f_*` for the function, `test_r_<rule>` for a standing rule, `test_d_*` for an earlier decision. Leave it out only for an unchanged ticket.
4. Make the reference patches, then at least one wrong solution with its `expect` file (the checks that must fail):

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

### The long session

One unattended `claude` session per run works through a queue of items for hours: plain, the kit, and the kit without its reviewer. When a call ends with items left the runner sends `Continue.` to the same session and counts a stall, once per run it kills the process tree mid-call and resumes, and it waits out a usage limit. Run it from a clean checkout of one commit:

```bash
bash tests/vs/long/run-long.sh --prepare kit-no-review                    # builds one setup, spends nothing
VS=1 VS_MODEL=<model> VS_CAP=120 bash tests/vs/long/run-long.sh --screen --total <usd>
VS=1 VS_MODEL=<model> bash tests/vs/long/run-long.sh --trial --total <usd>
VS=1 VS_MODEL=<model> bash tests/vs/long/run-long.sh --total <usd>        # the counted set
VS=1 VS_MODEL=<model> bash tests/vs/long/run-long.sh --resume-run <run> --total <usd>
bash tests/vs/long/run-long.sh --report
```

Use `--out <folder>` for a folder that survives a cleanup of `/var/tmp`, the same one for `--trial` and the counted set. A run that stopped (a signal, the total limit, an account problem) keeps its session: `--resume-run` goes on with it. `--help` lists the variables, among them `VS_HOURS`, `VS_TIMEOUT` and `VS_BUDGET_FLAG`.

The task is read from `tests/vs/long/task.conf`. `make` must create `world/` (the three repos, `bin/`) and `queue/` in the folder it is given, and `score` must write JSON about such a folder. The queue writes one JSON line per event to `queue_log`: `{"event": "next", "item": n, "epoch": seconds}` when item n is handed out and `{"event": "done"}` when nothing is left. The runner reads nothing else of the queue (`queue_state` in `long_account.py`); the scorer judges each item on the `HEAD`s recorded at the next handover, so a run that stopped halfway is scored for the items it handed in.

The probe kills the session `kill_delay` seconds after item `kill_after` is handed out (`task.conf`, or `VS_KILL_AFTER` and `VS_KILL_DELAY`). `CLAUDE_CODE_PROMPT_CACHE_TTL` (`5m` or `1h`, default `1h`) reaches every side alike and is recorded. `bash tests/vs/long/test-long-queue.sh` runs the runner on the real world, queue and scorer with a fake `claude` that applies the reference patches.

To add a task to the kit against plain comparison, follow "Add a task" in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#harder-tasks).
