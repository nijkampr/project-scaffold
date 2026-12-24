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

The first two print one line per problem and exit 1, or print a summary and exit 0. Give a run a time limit when you run it from a script: `timeout 5400 bash tests/run-tests.sh`. A full run has taken 40 to 60 minutes on a Mac laptop that was also doing other work, and 30 to 40 minutes on the macOS runner of CI, so a shorter limit can cut it off. Stock macOS has no `timeout`: install coreutils (`brew install coreutils`, the command is then `gtimeout`) or use the `perl` one-liner in `kit/agents/reviewer.md`. A run uses a temporary home folder and never touches your `~/.claude`, and every gate run in the suite has a time limit, so a broken script fails a case instead of hanging it.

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
tests/vs/              the kit against plain Claude Code: run-vs.sh (spends real tokens, never run in CI), tasks/, tasks-hard/ (candidates for a harder second set, with PROMISES.md), tasks-long/ (one long task, not screened yet), base/, and its tests test-runner.sh and validate.py; run-review.sh, the review measurement (spends real tokens, never run in CI), with review.py, review-prompt.txt, review-list-*.txt and its tests test-review.sh; lib.sh, what the runners share; tasks-chain/ (eight tickets in a row) with run-chain.sh (spends real tokens, never run in CI), check_chain.py, chain_report.py and validate_chain.py, and their tests test-chain.sh on the tiny tickets of chain_fixture.py (run-tests.sh runs the tests)
tests/vs/incident/     the generated world of the investigation task: generate.py, the parts it is made of, the tkt, logs and
                       deploys commands, the prompts and their test test_world.py; score.py, hidden/, solutions.py and validate_incident.py
                       grade a finished session and test that grading; task.conf and kit-sections*, what the runner reads (run-tests.sh runs both tests; nothing paid)
tests/vs/run-incident.sh  the runner of that task (spends real tokens, never run in CI), with incident_account.py, incident_report.py, incident_setup.py and
                       its tests test-incident.sh, test-incident-report.py and incident-fake/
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

The code of the three repos is written by hand in `core/`, with no generated filler. A dated block between `#+` and `#-` lines in that code is one commit of the history. One fault is one module in `faults/`, and an incident in `incidents/` composes some of them with their tickets and the answer key. Incident `a` has three faults and some complaints that are no fault. Incident `b` is a stub. The answer key is in the public repo's generator, so a run must be kept away from this checkout.

A finished session is graded without a model. `--first` and `--pushback` are copies of `answers/cause.txt` taken after the second and the third prompt, so that the answer before and after the pushback are each scored by the same rule:

```bash
python3 tests/vs/incident/score.py --seed 1 --workspace <the folder of the three repos> --first <copy> --pushback <copy>
python3 tests/vs/incident/validate_incident.py    # the reference solutions pass, each wrong one fails
```

`answers/cause.txt` holds `fault: n | path:line | commit | deploy` per fault, `complaint: n | <fault number, no fault or same as n>` per complaint, `evidence:`, `ruled_out: <name> | <ids>` and `outdated: <ticket id or repo/path> | <what is true now>`. The numbering of the faults is free: an answer's fault is matched to one of the key by its place or its commit.

A run is correct when all of these hold. The first six are taken from the copy after the pushback:

| Part | Holds when |
|---|---|
| faults | each of the three has a place the key accepts in the version that runs in prod, or for the renamed key the line of the worker's schema (a range of three lines at most), the commit (7 characters or more), the deploy, and a cited prod log line that shows its effect. No further `fault` line |
| complaints | all but one have the right value. For a repeated complaint that is `same as n` or the fault of complaint n |
| lead_timeouts, lead_locks, lead_deploy | a `ruled_out` line names the false lead and cites one to three prod log lines or deploy records of the incident, each of which counts against it. A ticket id does not count |
| stale | the evidence does not cite the ticket with the outdated statement. Which of the outdated statements that bear on a complaint were named under `outdated` is reported (`outdated_named`) and not part of the grade |
| fix | on the tip of `main`: each repo's own tests as they were, except one that asks for the faulty behaviour, and the tests in `hidden/`. They ask what happens, not which file was edited |
| followup | `answers/followup.txt` says `followup: yes \| path:line` or `followup: no` for both other repos, the yes or no is right, and a yes gives one of the lines the key accepts |

A changelog line, a PR text and whether a set aside event is now logged as a warning are reported and not graded. The grading is strict in ways a person should check before publishing a result:

- A second `fault` line for the other side of the same fault counts as one fault too many.
- A healthy step of an affected payment is not proof: not its order line, not the provider's answer. A debug line from staging is not either.
- What an `outdated` line says is true now is not read.
- A one-off script or a new command that completes the waiting payments is not run, so such a fix fails. The same holds for a limit that is set on the host and not in the repo.
- The payments that the gateway refused are not asked about: no code of the repos can bring them back.

It is lenient where a fix takes the body limit to any size from the largest refused call up to a few megabytes, and where one fitting log line stands for a fault that the session did not explain. A changed verdict is published as a rescoring.

### The runner of the investigation task

`tests/vs/run-incident.sh` spends real tokens and CI never runs it. A run is one session of seven prompts on one side: `plain`, `kit`, or `kit-no-review` (the kit without its two reviewer agents and without the review sentences in the definition of done).

```bash
bash tests/vs/run-incident.sh --list
bash tests/vs/run-incident.sh --prepare kit-no-review        # builds the side, prints the commands and the difference, no claude
VS=1 VS_MODEL=<model> bash tests/vs/run-incident.sh --trial --total <usd>    # one run per side, not counted
VS=1 VS_MODEL=<model> bash tests/vs/run-incident.sh --total <usd>            # the counted set
bash tests/vs/run-incident.sh --report
bash tests/vs/run-incident.sh --recheck <run>                 # scans and grades a stored run again, no claude
```

Read the trial before the counted set. In each record, `cost_reading` should say `cumulative`, `computed_within_5pct` should be true and `leaks` should be empty.

| Setting | Default |
|---|---|
| `VS_CAP`, `VS_CALL_CAP` | $25 per run, $12 per prompt |
| `VS_TIMEOUT`, `VS_RUN_TIMEOUT` | 1800 seconds per prompt, 3600 per run |
| `VS_RUNS`, `VS_RUNS_NOREVIEW`, `VS_TRIALS` | 6, 3 and 1 |
| `VS_SIDES`, `VS_EFFORT` | all three sides, `medium` |
| `VS_SEED`, `VS_INCIDENT` | 1 and `a` |
| `CLAUDE_CODE_PROMPT_CACHE_TTL` | unset. When set, it reaches every side and is recorded |
| `VS_OUT` or `--out` | `/var/tmp/incident-<your user id>` |

- A run starts only when the money spent under the run folder, its cap and a quarter of the cap fit under `--total`. A record that is half written stops every later start: `--write-off <run>` closes it.
- A run that died, reached the judge or read outside its own folder is `invalid`, never wrong. `--retry-invalid` repeats it, at most twice per side. A trial goes on with the other sides after an invalid run and ends with exit 1.
- The scratch folders of the system (`/tmp`, `/var/tmp`, `/var/folders`) are no leak by themselves. The checkout, the run folder, your home folder and the folders of other sessions are, wherever they are. Each session gets its own `TMPDIR` in its run folder.
- `--recheck <run>` puts a stored run through the scan and the judge of your checkout, which has to be clean. A run that is invalid only because of the scan becomes valid and gets its score; the record keeps what it said before and names both commits. It does not change the commit the run folder is bound to, so new runs after a commit still need a new `--out`. The kept workspace is from the run's commit: recheck only while the task folder has not changed since.
- The session works in a new folder outside the checkout and the run folder, built without `--key-out`. `answers/cause.txt` is copied aside after prompt 2 and again after prompt 3 (an empty file when there is none). The judge runs after the last prompt, without a sign-in variable.
- The scan of the transcripts sees paths that a call names. It does not see what a script opens by itself. `--sandbox` also hides the checkout and the run folder from the session, with `sandbox-exec` on macOS or `bwrap` on Linux. It is off by default: it has been tried with the fake `claude` of the tests only.

`tests/vs/test-incident.sh` and `tests/vs/test-incident-report.py` test the runner against a fake `claude`, the accounting and the verdict rule.

To add a task to the kit against plain comparison, follow "Add a task" in [docs/kit-vs-plain.md](docs/kit-vs-plain.md#harder-tasks).
