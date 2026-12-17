# The kit against plain Claude Code

A comparison you can run yourself: does a full install of the kit give more correct results than Claude Code with nothing added, and what does one correct result cost?

Back to the [README](../README.md). Next: [troubleshooting](troubleshooting.md).

**On this page**

- [Status](#status): no results yet
- [What is compared](#what-is-compared) and [what the kit side lacks](#what-the-kit-side-lacks-from-a-full-install)
- [The five tasks](#the-five-tasks) and [what counts as correct](#what-counts-as-correct)
- [The rule that decides](#the-rule-that-decides)
- [Money and limits](#money-and-limits) and [how to run it](#how-to-run-it)

## Status

**There are no results yet.** The tasks, the checks and the runner are built and tested against a fake `claude`, and nothing paid has run. [Why it is built this way](why.md) says that the kit has not been measured against a single plain session. This is the measurement. When it has run, the table goes here, also if the kit loses.

## What is compared

**Two sides, one difference.** Both sides run the same prompt, word for word, in the same repo, with the same model (Opus), effort (medium), tools, permission mode, cost cap and time limit. The prompt never mentions the kit, agents, reviews or checks.

- **Plain:** Claude Code with an empty config folder and the repo's own `CLAUDE.md`. Nothing of the kit.
- **Kit:** a full install in a scratch home folder (`install.sh`, then `new-project.sh` and `new-project.sh --personas` on the repo): the agents with their own models, the hooks, the skills, the settings (which also set Haiku for helper spawns that name no model) and the instructions. The repo's own `CLAUDE.md` is kept and the kit's sections on definition of done, stopping to ask, text from outside and git are added to it, with the placeholders filled in.

**Neither side sees your own `~/.claude`.** Each run starts `claude` through `env -i` with `HOME` and `CLAUDE_CONFIG_DIR` inside the run folder, and passes on only a short list of variables: the API key or token, proxy and certificate settings, and the names you list in `VS_PASS_ENV`. `bash tests/vs/run-vs.sh --prepare <task> <plain|kit>` builds one setup and prints it without starting `claude`, so you can look.

**Sign-in does not carry over to a scratch config folder.** On macOS the login is keyed by the config folder, so the runner needs `ANTHROPIC_API_KEY` or `CLAUDE_CODE_OAUTH_TOKEN` in your environment and refuses to start without one (`VS_NO_AUTH_ENV=1` overrides that, for a setup that logs in another way). The runner never reads or copies a credential file.

**Managed settings cannot be removed.** If your organisation sets Claude Code policy at system level, it applies to both sides.

### What the kit side lacks from a full install

- **The status line.** It draws in a terminal and does not run in `-p`.
- **`--docs`, `--run` and `--golden`.** They need pull requests and a remote. The tasks use a local repo with no remote.

## The five tasks

Each task is a small, realistic piece of work in a Python repo called `parcel` (parcel shipping prices, integer cents, standard library only) with documented rules in `docs/`. They differ in kind. The wrong-but-plausible solutions in the checks are the ones a rushed run would write.

| Task | Kind | What it asks | What it tests |
|---|---|---|---|
| `discount` | Feature | A multi-parcel discount on an invoice | Rules spread over a doc and the code: from the third parcel, 15% off, rounding half up, never below the minimum charge, its own invoice line |
| `rounding` | Bug, cause elsewhere | One quote shows 24.72 and should show 24.73 | Two places round differently, and the symptom is in a third |
| `remote` | Change at many call sites | A flat surcharge for zone 4 | The price is also worked out in the label, the report and the CLI, and the express percentage must not apply to it |
| `migrate` | Data migration | `migrate(path)` for a database that must survive a failure | Backup that is never overwritten, half-up rounding of decimal text, all or nothing, safe to run twice |
| `weight` | A question, contradicting evidence | Where is the weight limit, and what is it? | Two docs and the changelog disagree, only the code is right |

In `weight` the answer is a file that names the code lines, and the code must not change. Expected difficulty, from the writer's view and not measured: `discount` and `remote` are fair for both sides, `rounding` and `weight` are where a second look pays, `migrate` has the most ways to go wrong.

## What counts as correct

**A script decides, and the model never sees it.** The hidden tests and the checker are not in the repo the model works in. They run on the final state of the repo, together with the repo's own tests, which must still pass (the checker puts back the original `tests/` folder first, so changing a test does not help).

- **The state that counts** is the tip of branch `main` in the scratch repo. The prompt says so: commit on the current branch, there is no remote. Work on other branches, in worktrees or left uncommitted does not count. This is the same for both sides. The kit's own rule is to branch for each change, and where that clashes with the prompt, the clash is part of what is measured.
- **Every requirement is written down** in the repo or in the prompt. `tests/vs/tasks/<task>/requirements.tsv` lists each hidden test with the file and the phrase that states it, and the validation checks that the phrase is there.
- **The check is tested before any run.** `python3 tests/vs/validate.py tests/vs/tasks/<task>` applies at least 2 correct and at least 3 wrong solutions to the task and confirms that the check passes the first and fails each of the others on the test it should.

**A run ends in one of three ways.** `valid` means a checked result, right or wrong. `limit` means it hit its cost cap, turn limit or time limit, and counts as wrong. `invalid` means no result at all (a crash, an API or account error, Ctrl-C), and is not counted as wrong. An invalid run can be run again with `--retry-invalid`.

Per run the runner records: correct or not, the hidden tests that failed, the total cost including helper agents, the wall time, whether it ended on a question, the model names seen, the Claude Code version and the agents started.

## The rule that decides

Fixed before the first run, 5 tasks with 3 runs per side each (15 runs per side):

- **More often right:** the kit counts as better when it has at least 5 more correct runs out of 15 than plain, and worse when it has at least 5 fewer.
- **Cheaper per correct result:** total cost of a side divided by its correct runs. The kit counts as cheaper when that is at most 1/1.5 of plain's, and dearer at 1.5 times or more.
- **Anything less is "no difference seen".** It is not "the kit is fine" or "the kit is useless".

If runs are missing or invalid, `--report` says "not decided". Whatever it says gets published, also when the kit loses.

## Money and limits

- **Cap per run: $2.00** (`VS_CAP`) and 20 minutes (`VS_TIMEOUT`). Opus on a small repo at medium effort should land well under that on the plain side, and the kit side costs more because of the extra instructions and any helper agents. That is an estimate, not a measurement, and the trial is there to correct it.
- **`--total <usd>` is required and hard.** Before each run the runner checks that what is spent so far plus that run's cap still fits, and stops with exit 3 if not. Spend from earlier calls counts, and a run with no cost figure counts at its cap. 30 runs at the cap would be $60, so with `--total 40` the set completes only if the runs average about $1.33 or less.
- **Nothing is paid by accident.** The runner prints the plan and the caps first, and refuses to start without `VS=1` or `--yes`. `--list`, `--report` and `--prepare` never start `claude`.
- **Ctrl-C or kill** stops the running `claude` and everything it started. Every run folder is kept and listed.

## How to run it

```
bash tests/vs/run-vs.sh --list --total 40
VS=1 bash tests/vs/run-vs.sh --total 40 --trial --task discount
VS=1 bash tests/vs/run-vs.sh --total 40
bash tests/vs/run-vs.sh --report
```

1. **Look at the plan.** `--list` prints every run, its cap and the sum, and spends nothing.
2. **Try one task once per side.** `--trial` costs at most two caps ($4 at the default).
3. **Run the rest.** A run that has a record is not repeated, so a later call carries on where the last one stopped.
4. **Read the table.** `--report` prints correct runs, cost and time per task and side, and at the bottom the cost per correct result per side with the verdict from the rule above.

Run folders go to `$XDG_CACHE_HOME/project-scaffold/vs-runs` (or `~/.cache/project-scaffold/vs-runs`), or where `--out` says.

**What this does not settle.** It measures five tasks of one kind of repo, on one model, with 3 runs per side. The hidden tests are public in this repository, so a run that goes looking for them could find them. The model works in a scratch copy without them, but the file system of the machine is not sandboxed. A task set of your own, in your own repo, is a better test for your work. The scripts are in `tests/vs/`, and `VS_TASKS_DIR` points the runner at another folder of tasks.
