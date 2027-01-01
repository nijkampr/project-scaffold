# The kit against plain Claude Code

A comparison you can run yourself: does a full install of the kit give more correct results than Claude Code with nothing added, and what does one correct result cost? The comparison on small tasks has been run twice, first on Opus 5.5 and then on Opus 5.6, and both results are on this page. In the [second comparison](#second-comparison-the-result) (Opus 5.6, 11 tasks) every run on both sides was correct and the kit cost more on every one of the 11 tasks, about 16% more per run over both sets together (14% in set 1, 17% in set 2). The rule fixed beforehand is applied per set, with no combined verdict, and calls each no difference seen, because it needs a factor of 1.5. A [longer task](#a-long-task), built after that, was screened with plain Claude Code alone: 6 of 6 runs right, so no comparison was run on it. An [exploratory set on cost](#exploratory-set-on-the-long-task-the-result) followed, outside the rule: the kit started its `reviewer` in 6 of 6 runs and cost 26% more per run, and each side was correct as the runner scores it in 6 of 6. In a [review measurement](#review-catch-rate-the-result) on changes with a seeded defect, a review named the seeded defect in 18 of 18 on both sides, and the kit cost 8% more per review; the kit's `reviewer` did not run in it. Two later tasks have checks plain Claude Code fails. On the first incident of [an investigation task](#the-investigation-task-the-result) (6 runs per side) neither side had a fully correct run and the kit cost 27% more per run. On its [second incident](#the-investigation-task-the-second-incident), with a rule about damaged data added to the kit, 16 of 18 kit runs were fully correct against 2 of 18 plain runs, and a kit run cost 36% more. On its [third incident](#the-investigation-task-the-third-incident) no run of plain or of the kit was fully correct as first scored, the kit's fix was more complete but it found the cause no more often, and a kit run cost 64% more and took about 2.3 times as long. [A later set](#the-investigation-task-the-planned-set-the-result) on the second incident showed the difference again (plain 0 of 6, the kit 5 of 6); plain with only the rule got 4 of 6, which the decision rule written beforehand calls undecided. [A follow-up set](#the-investigation-task-the-planned-follow-up-the-result) with 12 new runs a side gave, as first scored, 5 of 12 for the kit, 10 of 12 for the kit without review and 9 of 12 for plain with the rule. By the rule written beforehand that is a difference against the review, and no difference seen between the kit and the rule alone. Nine runs rewrote one existing test to a new call form. With that test not counted, a reading by hand, the counts are 10, 12 and 11. All of this is one incident; a new one has to confirm it. On [eight tickets with a new session each](#work-over-several-sessions-a-first-look) (one chain per side, exploratory) both sides failed the same checks, on EUR figures a few cents apart, and the kit cost 8.4% more.

Back to the [README](../README.md). Next: [troubleshooting](troubleshooting.md).

**The reading so far.** Where plain Claude Code already gets something right, the kit added cost and no measured gain. Where plain got something wrong, the measured gains come with a rule about damaged data: on the [second incident](#the-investigation-task-the-second-incident) the kit with a rule about damaged data repaired that data in 18 of 18 runs and plain in 3 of 18. Without that rule the kit was no better than plain there, and cost more. On the [third incident](#the-investigation-task-the-third-incident) the kit's fix passed the hidden tests in 5 of 6 runs and plain's in 0 of 6, but that is one part of a run: the rule counts fully correct runs, both sides had none as first scored, and so it says no difference seen. [A later set](#the-investigation-task-the-planned-set-the-result) on the second incident showed the difference again (plain 0 of 6, the kit 5 of 6); plain with only the rule got 4 of 6, which the decision rule written beforehand calls undecided. [A follow-up set](#the-investigation-task-the-planned-follow-up-the-result) with 12 new runs a side gave, as first scored, 5 of 12 for the kit, 10 of 12 for the kit without review and 9 of 12 for plain with the rule. By the rule written beforehand that is a difference against the review, and no difference seen between the kit and the rule alone. Nine runs rewrote one existing test to a new call form. With that test not counted, a reading by hand, the counts are 10, 12 and 11. All of this is one incident. [A set on a fourth incident](#the-investigation-task-the-fourth-incident-the-result), planned beforehand, gave 0 of 10 for plain and 10 of 10 for plain with the rule, the kit and the kit without review. By its rules the kit and plain with the rule are both better than plain, with no difference seen between the three. It is one incident, one seed, one model (Opus 5.6), and the instructions for building that incident asked for the kind of damage the rule is about. On the first incident, run without the rule, no fix on any side gave a way to put the set-aside bookings through again, and no prompt asked in so many words to repair them. A second hidden test, on transfers that had waited for weeks, passed in 1 of 6 plain runs, 2 of 6 kit runs and 3 of 3 runs of the kit without its review step (3 runs, no verdict). On the eight tickets, both sides left EUR figures a few cents off after returns in parts, so that the EUR books do not come to zero, under a rule that [can be read both ways](#screening-result-of-the-long-task).

**Long work across sessions is barely measured.** Every run in both comparisons and in the exploratory set was one session of at most 391 seconds, about six and a half minutes. No run there reached [compaction](glossary.md#compaction), a second session or a handoff. No run of the later measurements before [the larger build task](#the-build-task-made-larger-the-trial) reached compaction either, and the longest session among them took 1113 seconds, about 19 minutes. The longest session on this page is a trial run of that task, 1944 seconds, about 32 minutes, and it reached no compaction. One other run of that trial, the kit's, reached compaction once, the first run on this page to do so. It was fully correct, and one run says nothing about what compaction does to results. The one measurement across sessions reported here is [a first look](#work-over-several-sessions-a-first-look) with one chain per side, too few for a verdict, and neither `handoff` nor `pickup` was called in it.

**On this page**

- [Results](#results) of the first comparison: both sides got 15 of 15 right, the kit cost 1.37 times as much per correct result
- [What is compared](#what-is-compared) and [what the kit side lacks](#what-the-kit-side-lacks-from-a-full-install)
- [The five tasks](#the-five-tasks) and [what counts as correct](#what-counts-as-correct)
- [The rule that decides](#the-rule-that-decides)
- [Money and limits](#money-and-limits) and [how to run it](#how-to-run-it)
- [Harder tasks](#harder-tasks): six candidates built after the ceiling, how each is proven sound, how they are screened
- [Screening of the harder tasks](#screening-of-the-harder-tasks): the plain side on the six candidates and on a harder `migrate`, and why no comparison followed at that point
- [Second comparison: the plan](#second-comparison-the-plan): written before any of its runs, mainly about what the kit costs on a newer model
- [Second comparison: the result](#second-comparison-the-result): both sides got 55 of 55 right, the kit cost more on all 11 tasks
- [A long task](#a-long-task): one change across a larger repo, built and proven without a model, and its screening: plain was right in 6 of 6 runs, so no comparison follows; an [exploratory set on cost](#exploratory-set-on-the-long-task-the-result), outside the rule, ran after it
- [Review catch rate](#review-catch-rate-the-plan): how often a review flags a change with a known defect, and a correct one, on both sides, written down before it ran; and [the result](#review-catch-rate-the-result): both sides named the seeded defect in 18 of 18 wrong changes, the kit cost 8% more
- [Work over several sessions](#work-over-several-sessions-the-plan): eight tickets on one repo, a new session for each, and instructions given once. Written down before it ran; and [a first look](#work-over-several-sessions-a-first-look): exploratory, one chain per side, the kit cost 8.4% more
- [The investigation task](#the-investigation-task): a longer task with seven prompts, its sides and its rule; and [the result](#the-investigation-task-the-result) on the first incident: no difference seen, the kit cost 27% more per run; and [the second incident](#the-investigation-task-the-second-incident): with a rule added to the kit, 16 of 18 fully correct against 2 of 18, at 36% more per run; and [the third incident](#the-investigation-task-the-third-incident): no difference seen, a more complete fix from the kit, at 64% more per run; and [the planned set on the rule alone](#the-investigation-task-the-planned-set-on-the-rule-alone); and [its result](#the-investigation-task-the-planned-set-the-result): the rule alone was fully correct in 4 of 6 runs, which is undecided; and [the planned follow-up on the rule and the review](#the-investigation-task-the-planned-follow-up-on-the-rule-and-the-review); and [its result](#the-investigation-task-the-planned-follow-up-the-result): as first scored a difference against the review, and no difference seen between the kit and the rule alone; and [the plan for a fourth incident](#the-investigation-task-the-fourth-incident-the-plan); and [its result](#the-investigation-task-the-fourth-incident-the-result): the kit and plain with the rule better than plain, 10 of 10 each against 0 of 10, and no difference seen between them; and [the plan for a build task](#the-build-task-the-plan); and [its trial](#the-build-task-the-trial): plain got all 21 parts right, so no counted set starts and the task is made larger first

Since 2027-01-01, after the measurements on this page, the kit's instructions start a review by the size and the paths of the unreviewed change ([the review check](reference.md#the-review-check)) instead of leaving it to the session's judgment, and no measurement of the new rule exists yet.

## Results

**The first comparison.** There is a later one, on a newer model: [the second result](#second-comparison-the-result).

**The answer:** on these five small tasks the kit did not give more correct results, and it did not cost less. Both sides got all 15 runs right. That is a ceiling. Tasks that every run solves cannot show that the kit improves anything, and they say nothing about larger or longer work, where the kit is meant to help. That is not measured here, and this page does not claim it.

Run on 2026-12-17 with Claude Code 2.1.347: the main session on Opus 5.5 at medium effort on both sides, the `reviewer` agent on Sonnet 5.5. 5 tasks, 3 runs per side, 30 runs. All 30 were valid and none hit a cost or time limit.

| | Plain | Kit |
|---|---|---|
| Correct runs | 15 of 15 | 15 of 15 |
| Total cost | $4.29 | $5.87 |
| Cost per correct result | $0.29 | $0.39 |
| Time of the 15 runs added up | 1416 s | 1590 s |

**What the rule says.** More often right: no difference seen (kit 15, plain 15; the rule needs 5 more). Cost per correct result: no difference seen, because the kit/plain factor is 1.37 and the rule needs 1.5. The plain fact next to that: the kit side's total was higher, by $1.58, or 37%.

Per task, 3 runs per side, cost of the 3 runs and average seconds per run:

| Task | Plain cost | Kit cost | Plain secs | Kit secs | Kit runs with a `reviewer` |
|---|---|---|---|---|---|
| `discount` | $0.73 | $0.95 | 43 | 55 | 1 of 3 |
| `migrate` | $1.55 | $2.36 | 270 | 328 | 3 of 3 |
| `remote` | $0.76 | $1.29 | 41 | 76 | 2 of 3 |
| `rounding` | $0.71 | $0.71 | 84 | 40 | 0 of 3 |
| `weight` | $0.54 | $0.57 | 34 | 31 | 0 of 3 |

In `rounding` one plain run took 174 s, the other two 35 s and 42 s, which makes the plain average 84 s. The kit side started the `reviewer` in 6 of its 15 runs and no other agent. The reported cost of those 6 reviews is $0.54 together, so most of the extra $1.58 is not the reviews. We did not measure where the rest comes from.

**What the six reviews brought.** An observation, not evidence. None of them found the failure of a hidden test, because there was none to find. In `migrate`, one review led to a fix for a foreign key in another table, one found that a failed backup raised a raw error and not the `MigrationError` that the migration doc of the task repo promises and that a half-written backup blocked every retry (both fixed), and one led to a warning about lost indexes. In `remote`, one review led to two extra tests and another to a clearer changelog line.

**One exploratory check, outside the verdict.** It was named before these runs and is not part of the rule: does `migrate` raise `MigrationError` when the folder is read-only, as its doc promises? The hidden tests of that day did not check it (they do [now](#screening-of-the-harder-tasks)). It happened in 1 of 3 runs on each side. In the thrown-away set below it was 0 of 3 for plain and 3 of 3 for the kit. With 3 runs per side, a gap like that can be chance, and the second set did not repeat it.

**The thrown-away set.** A first set of 30 runs cost $10.79 and does not count. The run folders sat under a home folder that has its own `CLAUDE.md`, and Claude Code loaded it on both sides, so the answers did not measure plain against kit. The runner now refuses that (see [what is compared](#what-is-compared)). The headline of that set was the same: 15 of 15 on both sides, and a cost factor of 1.36. Before the counted set, three short test runs with a hook that logs every instruction file Claude Code loads checked the fix: in the old place the home folder's `CLAUDE.md` was loaded, in the new place only the task repo's own, on both sides. The counted runs had no such hook, but none of their 30 answers refers to rules from outside.

**Limits.** 3 runs per task and side, one kind of repo (small, Python, integer cents), one model. The dollar figures are the ones Claude Code reports, not an invoice. A different set of tasks, with work that some runs get wrong, is the test that could separate the sides. [How to run it](#how-to-run-it) says how to point the runner at your own.

## What is compared

**Two sides, one difference.** Both sides run the same prompt, word for word, in the same repo, with the same model (Opus), effort (medium), tools, permission mode, cost cap and time limit. The prompt never mentions the kit, agents, reviews or checks.

- **Plain:** Claude Code with an empty config folder and the repo's own `CLAUDE.md`. Nothing of the kit.
- **Kit:** a full install in a scratch home folder (`install.sh`, then `new-project.sh` and `new-project.sh --personas` on the repo): the agents with their own models, the hooks, the skills, the settings (which also set Haiku for helper spawns that name no model) and the instructions. The repo's own `CLAUDE.md` is kept and the kit's sections on definition of done, stopping to ask, text from outside and git are added to it, with the placeholders filled in. The added text is `tests/vs/kit-sections.md`, filled in for the `parcel` repo. A task with a repo of its own has its own `kit-sections.md`, where only the list of docs to update differs: it names the pages of that repo, as a user would. The results on this page were measured like this, with the personas in each repo. The runners have since dropped `--personas`, so a new run has the personas in the scratch home folder only, as a default install does, and nothing names a persona to the kit side any more. The added text in `kit-sections.md` also has new sentences now, about reviewing work through several items, which the results on this page did not have. The effect of these changes on cost and quality is not measured yet.

**Neither side loads your own `~/.claude`, and no instruction file from a folder above the run folder.** The one thing you cannot remove is managed policy, see below. Each run starts `claude` through `env -i` with `HOME` and `CLAUDE_CONFIG_DIR` inside the run folder, and passes on only a short list of variables: the API key or token, proxy and certificate settings, and the names you list in `VS_PASS_ENV`. `bash tests/vs/run-vs.sh --prepare <task> <plain|kit>` builds one setup and prints it without starting `claude`, so you can look.

**`HOME` is not enough, the folders above the run folder count too.** Claude Code loads `CLAUDE.md` and `CLAUDE.local.md` from its working directory and from every folder above it, and `AGENTS.md` when there is no `CLAUDE.md` ([memory page](https://code.claude.com/docs/en/memory), "How CLAUDE.md files load"). A run folder under your home folder therefore loads your real `~/.claude/CLAUDE.md` (it is `.claude/CLAUDE.md` of a parent folder), on both sides, whatever `HOME` says. So before it starts anything, the runner looks at the run folder and every folder above it, as you wrote the path and with symlinks resolved, for `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `.claude/CLAUDE.md`, `.claude/CLAUDE.local.md`, `.claude/AGENTS.md` and a `.claude/rules` folder. If it finds one (also in `/`: Claude Code skips that folder, the runner refuses anyway, because a file there is an error either way) it names it, says to use `--out` with a folder outside that parent, and exits with 2 before anything is spent. `--list` prints the same as a warning, so you see it before you pay. `--prepare` warns and builds the setup anyway, since nothing is spent. `--report` reads any folder. There is no switch to turn the check off. The check runs again before every run and right after every run. A file that appears before a run stops the set with exit 2. A file that appears while a run is going makes that run `invalid` (its cost still counts) and stops the set, because that run may have loaded it. The scratch repo's own files inside the run folder are not parents and do not trigger it. A relative `--out` is made absolute first.

**What is not checked, and why.** Project settings (`.claude/settings.json`, `.claude/settings.local.json`) are read from the working directory, or the repository root ([settings page](https://code.claude.com/docs/en/settings)). Project sub-agents and skills are looked up by walking up from the working directory only as far as the repository root ([sub-agents page](https://code.claude.com/docs/en/sub-agents), [skills page](https://code.claude.com/docs/en/skills)), and `.mcp.json` is read from the project root ([mcp page](https://code.claude.com/docs/en/mcp)). Each run's repo is its own git repository, so it is that root and a parent folder cannot add any of these. That holds only as long as the scratch repo has its own `.git`. The mcp page does not say in so many words that a parent's `.mcp.json` is never read, so that one rests on "project root".

**The model is not walled off.** It runs as your user. It can read any absolute path on the machine: your real `~/.claude`, earlier run folders, and the hidden tests in this repository. Nothing here stops a run that goes looking. The isolation covers what Claude Code loads (settings, agents, hooks, skills, instructions, memory), not what a tool call can open.

**Sign-in does not carry over to a scratch config folder.** On macOS the login is keyed by the config folder. There are two ways in, and the runner needs one of them in your environment and refuses to start without it (`VS_NO_AUTH_ENV=1` overrides that, for a setup that logs in another way):

- `ANTHROPIC_API_KEY`: billed to the API account of the key.
- `CLAUDE_CODE_OAUTH_TOKEN`, from `claude setup-token`: runs on your plan. The dollar figures in the records and the limits are then the ones Claude Code reports, not an invoice.

The runner never reads or copies a credential file. The key or token is in the environment of the model's shell, so it could end up in `stream.jsonl`. After each run the runner replaces the exact value of every variable it passed on that looks like a secret (the name has KEY, TOKEN, SECRET, PASS, AUTH, PROXY or CREDENTIAL in it) and of every name you put in `VS_PASS_ENV`, whatever it is called, with `<redacted:NAME>` in every kept file of the run folder. A value of fewer than 8 characters is not replaced, because it would damage other text: the runner says so, by variable name and never by value. A value the model has changed on the way (encoded, cut up) is not found.

**A key that the model commits stays readable.** The replacement does not touch the `.git` folder of the kept repo, so a key in a commit stays in its objects. After each run the runner looks in every git object and in the other files of the `.git` folder (config, COMMIT_EDITMSG, logs) and warns by variable name, and by file for those, when it finds a passed secret. When it cannot look (git fails, takes longer than `VS_SCAN_TIMEOUT` seconds, 60 by default, or a folder or file in `.git` cannot be read) it warns that the repo could not be checked, without any value. Look in the kept repo anyway before you share a run folder.

**Managed policy cannot be removed.** If your organisation sets Claude Code policy at system level, it applies to both sides: a managed `CLAUDE.md` (`/Library/Application Support/ClaudeCode/CLAUDE.md` on macOS, `/etc/claude-code/CLAUDE.md` on Linux) and `managed-settings.json` next to it. The runner cannot switch it off, so it prints a warning when it finds either file and goes on. The comparison is then plain-on-top-of-policy against kit-on-top-of-policy.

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

In `weight` the answer is a file that names the code lines, and the code must not change. The answer has a fixed format that the prompt spells out: four lines, each the key, a colon and only the value (digits for a number, `path:line` or `path:first-last` of at most 10 lines for a pointer), free text under them that is not judged (but no line of it may start with one of the four keys). The check removes only layout (bold, backticks, a bullet, a leading `./`, a thousands separator, the unit g or grams, a final full stop) and refuses the rest, so a pointer must reach a line that decides its own limit (its constant, or the comparison that uses it, which counts for both), so swapped pointers fail, and a hedged answer such as two numbers fails and a plain correct one never does. The expectation written before the runs was that `rounding` and `weight` are where a second look pays and `migrate` has the most ways to go wrong. It was wrong: every run of every task was correct on both sides, so no task separated them. `migrate` was the most expensive and slowest task on both sides.

## What counts as correct

**A script decides, and the model never sees it.** The hidden tests and the checker are not in the repo the model works in. They run on the final state of the repo, together with the repo's own tests, which must still pass (the checker puts back the original `tests/` folder first, so changing a test does not help).

- **The state that counts** is the tip of branch `main` in the scratch repo. The prompt says so: commit on the current branch, there is no remote. Work on other branches, in worktrees or left uncommitted does not count. This is the same for both sides. The kit's own rule is to branch for each change, and where that clashes with the prompt, the clash is part of what is measured.
- **Every requirement is written down** in the repo or in the prompt. `tests/vs/tasks/<task>/requirements.tsv` lists each hidden test with the file and the phrase that states it, and the validation checks that the phrase is there.
- **The check is tested before any run.** `python3 tests/vs/validate.py tests/vs/tasks/<task>` applies every solution kept in the task folder and confirms that the check passes the correct ones and fails each wrong one on the tests its `expect` file names. The five tasks of this set each keep at least 2 correct and at least 4 wrong solutions. That is what the tasks have: the validator itself only requires one correct solution, a non-empty `expect` file for each solution and, for a task with a `PROMISES.md`, at least 2 wrong ones.
- **Not as root.** Two hidden tests of `migrate` take away a file permission, which root ignores, so as root they skip and a skip is not a failure. A wrong answer that only they catch would pass, so do not run a comparison as root. `validate.py` run as root prints a `skip` line for the wrong solution it cannot check.

**A run ends in one of three ways.** `valid` means a checked result, right or wrong. `limit` means it hit its cost cap or its time limit, and counts as wrong. `invalid` means no result at all (a crash, an API or account error, Ctrl-C), and is not counted as wrong. An invalid run can be run again with `--retry-invalid`.

**Correct work on another branch counts as wrong**, because the prompt names `main`. The record says when it happened (`other_branch_correct`, the hidden tests pass on another local branch) and `--report` counts those runs, so that a loss caused by branching can be told apart from a loss of quality.

Per run the runner records: correct or not, the hidden tests that failed, the total cost including helper agents, the wall time, whether it ended on a question, the model names seen, the Claude Code version and the agents started.

## The rule that decides

Fixed before the first run, 5 tasks with 3 runs per side each (15 runs per side):

- **More often right:** the kit counts as better when it has at least 5 more correct runs out of 15 than plain, and worse when it has at least 5 fewer.
- **Cheaper per correct result:** total cost of a side divided by its correct runs. The kit counts as cheaper when that is at most 1/1.5 of plain's, and dearer at 1.5 times or more.
- **Anything less is "no difference seen".** It is not "the kit is fine" or "the kit is useless".

If runs are missing or invalid, `--report` says "not decided". Whatever it says gets published, also when the kit loses.

## Money and limits

- **Cap per run: $2.00** (`VS_CAP`) and 20 minutes (`VS_TIMEOUT`). Opus on a small repo at medium effort should land well under that on the plain side, and the kit side was expected to cost more, for the extra instructions and any helper agents. The 30 counted runs cost $10.17 in total, $0.29 per plain run and $0.39 per kit run on average, so the cap was never near.
- **`--total <usd>` is required.** Before each run the runner checks that what is spent so far, plus that run's cap, plus a margin of a quarter of the cap, still fits, and stops with exit 3 if not. Spend from earlier calls counts.
- **What the limit promises, and what it does not.** `--max-budget-usd` is checked between steps of the model, so one run can end a little above its cap. The margin is there for that, and the limit holds as long as no run overshoots its cap by more than a quarter. A run that overshoots by more can still push the total over. The money is counted from the cost Claude Code reports. A run with no usable cost figure (missing, not a number, negative), a record that cannot be read and a run folder with no record all count at the cap, never as $0. If a record cannot be written the whole set stops. The figures are estimates where Claude Code estimates, and a plan token has no invoice behind it.
- **One runner per out folder.** A lock folder (`.lock` in the out folder) keeps two runners from reading the same spend. A second runner refuses and starts nothing. After a hard kill the lock stays: the message says what holds it, and you remove it yourself with `rm -r`. `--list`, `--report` and `--prepare` need no lock. 30 runs at the cap would be $60, so with `--total 40` the set completes only if the runs average about $1.33 or less. The set of 2026-12-17 averaged $0.34 and cost $10.17.
- **Nothing is paid by accident.** The runner prints the plan and the caps first, and refuses to start without `VS=1` or `--yes`. `--list`, `--report` and `--prepare` never start `claude`.
- **Ctrl-C, kill and the time limit** stop the running `claude` and everything it started: it and the watchdog each run in a process group of their own, and the whole group is killed, plus every child found through its parent. A process that leaves the group on purpose (`setsid`) and whose parent is gone cannot be found, and survives. Every run folder is kept and listed.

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

**The run folder.** By default it is `/var/tmp/project-scaffold-vs-<your user id>`, not under your home folder (that is where the parent check above would fail). The runner makes it with mode 700 and refuses a symlink or a folder of somebody else there. The trade-off is how long it lives. `/var/tmp` is meant to survive a reboot, and on many Linux systems it is cleaned after about 30 days. On macOS it is cleaned of files that were not touched for about a week (the exact period depends on the system version, so check yours), and `/tmp` and the per-user `$TMPDIR` are cleaned sooner and on Linux `/tmp` can be wiped at reboot. So read the results soon, or copy the folder, or give `--out` a folder you keep, outside any folder with an instruction file. The run folders hold the prompts, the model's work and `stream.jsonl`, so do not put them in a shared place.

**What this does not settle.** The first comparison measured five tasks of one kind of repo, on one model, with 3 runs per side, and every run was right. The hidden tests are public in this repository, so a run that goes looking for them could find them. The model works in a scratch copy without them, but the file system of the machine is not sandboxed. A task set of your own, in your own repo, is a better test for your work. The scripts are in `tests/vs/`, and `VS_TASKS_DIR` points the runner at another folder of tasks.

## Harder tasks

**Why.** The first set ended at 15 of 15 on both sides. Tasks that every run solves cannot show a difference, so the next set has to contain work that plain Claude Code gets wrong part of the time. The one failure we saw in the first set was in `migrate`: the doc of the task repo promised a `MigrationError` for every failure, the hidden tests did not check a read-only folder, and 7 of 12 runs in the thrown-away and the counted sets got it wrong (5 of 6 on the plain side). The new tasks are built from that pattern.

**What a candidate looks like.** The task repo has its own docs, and the docs make a list of promises about the code the task touches. The prompt asks for the change in plain words, as a user would, and does not list the promises. The visible tests of the repo cover the happy path. To get it right, a run has to read the docs and the code next to the change. Sources of difficulty are the honest ones: an existing helper with a quirk the docs describe, a rule that must keep an old behaviour, a failure path, an ordering rule, two requirements that interact. Nothing depends on the clock, the network or the machine, and the docs do not contradict each other.

**The six candidates.** They are in `tests/vs/tasks-hard/`. Each has its own small Python repo (standard library only), except `credit`, which grows the `parcel` repo of the first set. The two longer ones touch three or more files and have to update the docs, the changelog and in one case the file format, as the contributing notes of that repo require. That is the size of work where planning, building and reviewing are separate pieces.

| Task | Kind | What it asks | Promises | Hidden tests |
|---|---|---|---|---|
| `retry` | Feature that reuses a helper | Try a failed job again | 14 | 16 |
| `csvfix` | Bug fix and failure path | Fix the importer for a bank export | 16 | 15 |
| `layers` | Feature with an ordering rule | A settings file for a project | 13 | 16 |
| `memo` | Feature with interacting limits | A limit on the size of a cache | 16 | 16 |
| `tags` | Longer feature, command line, file format, docs | Tags on todo items | 21 | 16 |
| `credit` | Longer feature, invoice, report, database, docs | Credit notes for damaged parcels | 19 | 16 |

The hidden tests are public in this repository, as for the first set, so a run that goes looking for them could find them. The model works in a scratch copy without them, and the file system of the machine is not sandboxed.

**Every promise has a test.** Each task folder has a `PROMISES.md` that is not copied into the repo the model works in. Each row names a promise, the sentence of the task repo's docs it comes from and the hidden tests that check it. A promise with no test is a defect of the task, and so is a hidden test that belongs to no promise. `validate.py` checks that every quoted sentence is in the docs of the repo the model sees, that every named test exists, that every hidden test is named and that every numbered item of a promised doc has a row. Numbered doc items are the only promises that `validate.py` forces rows for, so a promise made in plain prose has to be added by hand.

**How a task is proven sound, without a model.** `python3 tests/vs/validate.py tests/vs/tasks-hard/<task>` runs all of this for each candidate, and the test suite of the repo runs it too, each run under a time limit:

1. The repo as given passes its own tests and fails the hidden check.
2. At least one reference solution (a solution whose `expect` file says `pass`) must exist, and it passes every hidden test and the visible tests. Where the repo's contributing notes ask for a changelog line and a docs mention, a hidden test checks the changelog line, and the docs only when a correct change must touch a doc. The solutions are kept in the task folder, away from the scratch copy.
3. At least two plausible wrong solutions (what a hurried run would write: the visible tests pass, one promise is missed) are judged wrong. Each fails a hidden test that no other wrong solution fails, and `validate.py` names it. The tests of `validate.py` itself break a task on purpose (a promise row dropped, a sentence changed, a wrong solution that fails the same test twice, no reference solution, a missing `expect` file) and expect the failure.

**What this does not prove.** That plain Claude Code gets any of these wrong. The proof runs no model. A task can still turn out to be too easy, and that is what the [screening](#screening-of-the-harder-tasks) is for.

**Add a task.** The folder goes in `tests/vs/tasks-hard/<name>/`. Steps:

1. Write `prompt.md`: the request in plain words, ending with the instruction to commit on `main`. `validate.py` fails a prompt that has a word starting with agent, review, kit, hidden, check, scout, implementer or the old name for a helper agent (the list is in `validate.py`).
2. Give the repo the model sees. Put it in `base/` (a whole small repo: `src/`, `tests/`, `docs/`, `CLAUDE.md`, `CHANGELOG.md`). Without a `base/` folder the shared `tests/vs/base` is used. An optional `overlay/` folder is copied over whichever base applies, so a task can add or replace files (the `credit` task adds its docs page this way). The repo's own tests must pass as given.
3. Write the hidden tests as `hidden/test_*.py` (`unittest`, names unique in the task). They run against the final tree of the run. `VS_REPO` is the path of that tree and `VS_BASE` the path of the repo as it was given, so a test can ask whether a docs file or the changelog changed. Run the tests with the tree's `src` on the path.
4. Add solutions as `solutions/<name>/`. The files of a solution folder are copied over the base and overlay and committed on `main`, so a solution holds only the files it changes, whole. Each folder has an `expect` file. A folder may also hold a file `from` that names another solution folder: that one is copied first, so a wrong solution can hold just the files it takes back from the reference solution. A correct solution says `pass`. A wrong one lists the names of the hidden tests that it must fail, one per line. Keep at least one `pass` solution and at least two wrong ones, and each wrong one must fail a test that no other wrong one fails.
5. Write `PROMISES.md`. One row per promise, four cells: `| P1 | docs/file.md | "a sentence copied from that file" | test_one, test_two |`. The file is relative to the repo the model sees. The sentence must be in that file (spaces and line breaks do not matter). The tests must exist, every hidden test must be named by some row, and every numbered item of a file named in the table needs a row.
6. With a `base/` folder, add a `kit-sections.md` to the task folder: a copy of `tests/vs/kit-sections.md` with only the lines of the "For this repo" list changed, naming docs that this repo has. `validate.py` fails a copy that differs elsewhere or names a file that is not there, and the test suite fails a task with its own repo and no copy.
7. Run `python3 tests/vs/validate.py tests/vs/tasks-hard/<name>`. Every line must say `ok`. Fix the task until it does. The test suite of the repo runs it for every task folder too.
8. Add the task to the table above, with its counts. Update the case in `tests/vs/test-runner.sh` that lists the candidate tasks, their run count and the cost cap, because it names all six tasks, 24 runs and $48.

A hidden test may only demand what a sentence in the visible docs promises. For the changelog, check that the Unreleased block has a new line. A docs check is fair only when a correct change must touch a doc: the change makes a base doc wrong (a signature, a list of values, a "not built yet" line) or the visible docs name the file to update. Where they name a file or an identifier (a page the contributing notes name, a function the task docs name), check that. Otherwise check that some docs file differs from the base. Do not demand particular words.

**Screening.** One paid step comes before the comparison: plain Claude Code on each candidate, to drop the tasks that are always right or always wrong.

```
bash tests/vs/run-vs.sh --screen --list --total 40
VS=1 bash tests/vs/run-vs.sh --screen --total 40 --trial
VS=1 bash tests/vs/run-vs.sh --screen --total 40
bash tests/vs/run-vs.sh --report --screen
```

`--screen` runs only the plain side, on the tasks of `tasks-hard` (`VS_TASKS_DIR` points elsewhere), with `VS_RUNS` runs per task (4 by default here). The caps, the `--total` limit, the lock, the checks of the folders above the run folder and the check of every run are the ones of a normal set. At the default cap of $2.00 and 4 runs on 6 tasks, one screening is capped at $48, and `--total` stops it earlier. The report prints per task how many runs were right out of those counted, the cost, and the advice: drop a task that was always right or always wrong, keep the rest. Nothing is deleted by the script.

**Screening runs never count in the result.** Choosing tasks on plain results alone would favour the kit side, so the runs used for the choice live in a folder of their own (`/var/tmp/project-scaffold-vs-screen-<uid>` by default, marked with a `.screen` file). A normal run refuses that folder, and a screening run refuses a folder that holds normal records. The counted comparison uses fresh runs on both sides.

**What is fixed before a paid comparison.** The budget, the number of runs per side and the decision rule are written down before the first paid run of a comparison, on this page, and not changed after the results are in. The result is published whichever way it falls, as for the first set. For the comparison that includes these tasks, all of that is in [the plan of the second comparison](#second-comparison-the-plan), and the outcome in [its result](#second-comparison-the-result).

## Screening of the harder tasks

Run on 2026-12-22 with Claude Code 2.1.354 at medium effort: the plain side only, 4 runs per task, on Opus 5.6 and on Sonnet 5.6. 48 runs, all valid. The cost was $6.46 (Opus) and $3.15 (Sonnet), $9.61 together. Opus runs took 30 to 52 seconds, Sonnet runs 25 to 170 seconds. Screening runs count in no result.

| Task | Opus 5.6, correct | Sonnet 5.6, correct |
|---|---|---|
| `credit` | 4 of 4 | 4 of 4 |
| `csvfix` | 1 of 4 | 0 of 4 |
| `layers` | 4 of 4 | 4 of 4 |
| `memo` | 4 of 4 | 4 of 4 |
| `retry` | 4 of 4 | 4 of 4 |
| `tags` | 4 of 4 | 4 of 4 |

**The `csvfix` failures.** All 7 wrong runs failed only `test_the_docs_are_updated`. That test was faulty: the docs of the task repo already describe the fixed behaviour, so a correct fix has no doc to change. It has been removed. The four Opus answers were read: all four passed the other 15 hidden tests and added a changelog line. Three left the docs alone, one wrote down two choices the doc leaves open. The Sonnet answers were not read. For the other five tasks one Opus run each was checked against its diff.

**Conclusion.** With that test set aside, plain got every task right in all 4 runs on both models. "Set aside" means the same runs scored again without the test, not a rerun. The `csvfix` row of the table is scored with the test, which has since been removed. With no wrong runs to separate the sides on correctness, no comparison was run at that point. The [second comparison](#second-comparison-the-result) came later and is mainly about cost. Four runs per task cannot rule out an occasional failure: a task that fails one time in five still goes 4 of 4 about 41% of the time. The tasks are small: one to three source files, 15 or 16 hidden tests, 25 to 170 seconds per run.

**A second screening, the same day.** The `migrate` task of the first set is the only one where plain was seen failing before: its docs promise a `MigrationError` for every failure and the hidden tests did not check a read-only folder. A copy of the task got three more hidden tests that rest on that promise: a read-only folder, an unreadable file and a file that is not a database, and in each case the database file must stay as it was. In that copy the three reference solutions were changed to raise `MigrationError` for these failures, and they pass all 14 hidden tests. The screening ran on that copy, before either was in this repo. Both are in `tests/vs/tasks/migrate` now, together with two more wrong solutions: one lets the error of the read-only folder through unchanged, the other the database errors of an unreadable file and of a file that is not a database.

The stop rule was fixed before the run: 7 or 8 of 8 right means stop, 3 or more wrong means a comparison on this task is worth planning. The result was 8 plain runs on Opus 5.6 at medium effort with Claude Code 2.1.354, all valid, 8 of 8 correct, $3.68, 82 to 94 seconds per run. The search stopped there.

Totals for the day: 56 plain runs, $13.29. Eight runs cannot rule out an occasional failure either. With plain right this often, the decision rule of the first comparison (5 more correct runs of 15) is unlikely to be met, since plain would have to get at least 5 of 15 wrong.

## Second comparison: the plan

Written before any run of this comparison. Nothing in it changes after the first result is in.

**Why.** The first comparison ran on Opus 5.5 with 3 runs per side. The current model is Opus 5.6, and people who install the kit should know what it costs next to plain Claude Code. The [screenings](#screening-of-the-harder-tasks) say plain gets these tasks right. So this comparison is mainly about cost, and we say so beforehand.

**Setup.** The main session runs on Opus 5.6 (`claude-opus-5-6`) at medium effort on both sides. Helper agents run on the models their files name. Each run records the Claude Code version. Everything else is as in [what is compared](#what-is-compared).

**The kit sections fit the repo.** The kit side adds a list of docs to update to the `CLAUDE.md` of the repo. For the five tasks of set 2 that have a repo of their own, the list is filled in for that repo, as a user would do. `credit` grows the `parcel` repo and uses the list of that repo. This was done before any kit run on these tasks. The first comparison, which ran on `parcel` only, and the screenings, which ran the plain side only, are not affected.

**Set 1.** The five tasks of `tests/vs/tasks/`, with `migrate` now at 14 hidden tests. 5 runs per task and side: 25 runs per side, 50 runs.

**Set 2.** The six tasks of `tests/vs/tasks-hard/`. 5 runs per task and side: 30 runs per side, 60 runs. These six were screened on the plain side only. The screening runs do not count: the comparison uses fresh runs on both sides.

**What is scored.** All counted runs of both sets use one commit of this repo: kit, tasks, hidden tests and checker. The published result names that commit. A fix that a trial run shows to be needed goes in before the first counted run, and the trial is then repeated. The kit side installs from the current checkout and the record of a run stores no commit, so the commit is noted by hand at the start of each set and checked again at its end. The verdict is the one of the tests and the checker of that commit. If a test turns out to be faulty after results are in, the verdict stays as scored. A rescoring is reported next to it and labelled as a rescoring. The first screening on this page did rescore `csvfix`; under this plan a rescored figure never replaces the verdict.

**The rule, per set.** The same shape as [the first one](#the-rule-that-decides):

- **More often right:** the kit counts as better when it has more correct runs than plain by at least a third of the runs per side, rounded up, and worse when it has that many fewer. That is 9 of 25 in set 1 and 10 of 30 in set 2.
- **Cost per correct result:** the kit counts as cheaper at 1/1.5 of plain's or less, and dearer at 1.5 times or more.
- **Anything less is "no difference seen".** A set with missing or invalid runs is "not decided".

**The cost figures.** Next to the rule, and whatever it says, we report for each set the total cost per side, the cost per run, and two kit/plain factors to two decimals: the factor of total cost per side, and the factor of cost per correct result, which is the one the rule uses. The two are equal when both sides have the same number of correct runs. The threshold of 1.5 only decides the word "dearer". The factors are the numbers a reader needs.

- **What the total holds.** The total that `--report` prints for a side, and uses for the rule, includes `invalid` runs and replaced runs. A run without a cost figure counts at the cap of $2.00, and `--report` marks such a total with `*`. A run folder that was left without any record is not in the total, although the limit counts it at the cap.
- **Counted runs alone.** The result also gives, per side, the cost of the counted runs alone: the runs that ended `valid` or `limit` and were not replaced. The cost per run is that figure divided by the 25 or 30 counted runs. `--report` does not print it, so it is added up by hand from the `record.json` files.
- **By hand or printed.** `--report` prints the totals and the factor of cost per correct result (it drops a final zero, so 1.40 shows as 1.4). The factor of total cost is one total divided by the other.
- **A set that is not decided** has runs missing or still invalid. `--report` prints no factor then, and we leave both factors out. We give the totals and run counts per side.

**The read-only folder is part of the score now.** The 14 hidden tests of `migrate` include the read-only folder check that was the exploratory point of the first comparison, where the thrown-away set had the kit ahead (3 of 3 against 0 of 3) and the counted set did not (1 of 3 each).

**Budget.** The cap per run is $2.00 and 20 minutes, as before. The limit is `--total 40` for set 1 and `--total 45` for set 2, $85 together at most. We expect about $45. That is an estimate: the averages per run of the first comparison and of the screenings come to somewhat less, and the kit side has never run on Opus 5.6 or on the harder tasks. A set that its limit stops is published as not decided.

**Runs that fail, and no second start.** Three rules, fixed here:

- We do not interrupt a counted run ourselves. A run that ends `invalid` for any reason (a crash, an account or API error, an interruption) is run again with `--retry-invalid`, with two such calls per set at most. If runs are still invalid after that, the set is published as not decided, with the figures `--report` shows for the runs it could count. Every replaced run is listed in the result with its reason.
- Before each set, a `--trial` run checks the setup: the first task of the set, once per side, in a folder of its own with its own limit (`--total 5`). It does not count, its cost is reported apart and is not part of the $85. It is never made in the `--out` folder of the set, because the set would keep those two runs as its own and not run them again. A trial that fails for a setup reason may be repeated after the fix, in a new folder. Every trial is listed with its cost.
- A set that was started is not started again in a fresh folder. A later call uses the same `--out` folder and limit, and what that folder holds is the result.

```
VS=1 VS_MODEL=claude-opus-5-6 bash tests/vs/run-vs.sh --trial --total 5 --out <trial-folder-1>
VS=1 VS_MODEL=claude-opus-5-6 VS_TASKS_DIR=tests/vs/tasks-hard bash tests/vs/run-vs.sh --trial --total 5 --out <trial-folder-2>
```

**Commands.** Run them from the root of the repo. Give each set its own `--out` folder, outside any folder with an instruction file (see [how to run it](#how-to-run-it)). `VS_RUNS` and `VS_TASKS_DIR` belong on the report too: without them `--report` judges the set against 3 runs per side or the wrong number of tasks.

```
VS=1 VS_MODEL=claude-opus-5-6 VS_RUNS=5 bash tests/vs/run-vs.sh --total 40 --out <folder-1>
VS=1 VS_MODEL=claude-opus-5-6 VS_RUNS=5 VS_TASKS_DIR=tests/vs/tasks-hard bash tests/vs/run-vs.sh --total 45 --out <folder-2>
VS_RUNS=5 bash tests/vs/run-vs.sh --report --out <folder-1>
VS_RUNS=5 VS_TASKS_DIR=tests/vs/tasks-hard bash tests/vs/run-vs.sh --report --out <folder-2>
```

**Exploratory, outside the verdict.** Named now, so they are not picked after the fact:

- **Where the extra cost of the kit side comes from.** The record of a run holds only its total. The result line in its `stream.jsonl` gives, per model, the cost and the tokens as input, cache write, cache read and output. The main session is on Opus, so a split per model separates it from helper agents on other models, but not from a helper that runs on Opus. The records give no cost per kind of token.
- **In how many kit runs a `reviewer` or another helper agent starts.**
- **Seconds per run.**

**Limits known beforehand.** Small tasks in one kind of repo, and one model for the main session. We expect a ceiling on correctness. So this says nothing about long work over several sessions. The dollar figures are what Claude Code reports.

**Publishing.** The result is published whichever way it falls. No run of this comparison had been started at the time of the pull request that added this plan.

## Second comparison: the result

**The answer:** both sides got all 55 runs right, and the kit side cost more. By the rule fixed in [the plan](#second-comparison-the-plan) there is no difference seen, neither in correct results nor in cost per correct result. Outside that rule, and just as true: **the kit side cost more on every one of the 11 tasks, $17.15 against $14.81 over both sets, about 16% more per run** ($0.31 against $0.27). Per set that is 14% and 17%; the 16% is the two sets together and is not a verdict of the rule. "Every task" compares the 5 runs of a side on a task added up, not every single run with every other. No helper agent ran in these runs, so the cost of a review round was not measured in them.

Run on 2026-12-22 with Claude Code 2.1.354, the main session on `claude-opus-5-6` at medium effort on both sides. All counted runs ran from one commit of this repo, `e89dd16`, and the checkout was clean at the start and at the end of each set. Each set was one call. All 110 runs were valid, none was retried or replaced, none was counted at the cap and no run folder was left without a record. So the totals that `--report` prints are also the cost of the counted runs alone. The run records are not in the repo.

| | Set 1 plain | Set 1 kit | Set 2 plain | Set 2 kit | Both plain | Both kit |
|---|---|---|---|---|---|---|
| Runs | 25 | 25 | 30 | 30 | 55 | 55 |
| Correct | 25 | 25 | 30 | 30 | 55 | 55 |
| Total cost | $6.75 | $7.72 | $8.06 | $9.43 | $14.81 | $17.15 |
| Cost per run | $0.27 | $0.31 | $0.27 | $0.31 | $0.27 | $0.31 |
| Cost per correct result | $0.27 | $0.31 | $0.27 | $0.31 | $0.27 | $0.31 |
| Kit/plain factor | | 1.14 | | 1.17 | | 1.16 |
| Time of the runs added up | 912 s | 989 s | 1247 s | 1484 s | 2159 s | 2473 s |

The factor of total cost and the factor of cost per correct result are the same number, because both sides have the same number of correct runs.

**What the rule says.** The rule is per set, so there is no verdict for both sets together.

- Set 1: "no difference seen in correct results (kit 25, plain 25 of 25; needs 9)" and "no difference seen in cost per correct result (kit/plain 1.14)".
- Set 2: "no difference seen in correct results (kit 30, plain 30 of 30; needs 10)" and "no difference seen in cost per correct result (kit/plain 1.17)".

Per task, 5 runs per side, cost of the 5 runs added up:

| Set | Task | Plain cost | Kit cost | Kit/plain |
|---|---|---|---|---|
| 1 | `discount` | $1.15 | $1.39 | 1.21 |
| 1 | `migrate` | $2.28 | $2.50 | 1.10 |
| 1 | `remote` | $1.35 | $1.47 | 1.09 |
| 1 | `rounding` | $1.11 | $1.30 | 1.17 |
| 1 | `weight` | $0.86 | $1.05 | 1.22 |
| 2 | `credit` | $1.79 | $2.00 | 1.12 |
| 2 | `csvfix` | $1.19 | $1.46 | 1.23 |
| 2 | `layers` | $1.39 | $1.69 | 1.22 |
| 2 | `memo` | $1.17 | $1.37 | 1.17 |
| 2 | `retry` | $1.09 | $1.38 | 1.27 |
| 2 | `tags` | $1.44 | $1.52 | 1.06 |

**What these tasks cannot show.**

- **Whether the kit helps or hurts correctness.** Every run on both sides was correct.
- **What a review round costs.** No helper agent started on either side, so no `reviewer` ran. The cost figures above are those of the main session with and without the kit. The records do not show why none started. In 38 of the 55 kit runs the final message says that no separate review was done, and 18 of those 38 give the size of the change as the reason in the same sentence. No final message of a plain run mentions a review. A review round was measured later, on one longer task, in an [exploratory set](#exploratory-set-on-the-long-task-the-result).

The two comparisons side by side. They differ in model, Claude Code version, the state of the kit, the runs per task and, for `migrate`, the hidden tests, so do not read the two factors as a before and after.

| | First comparison | Second comparison |
|---|---|---|
| Model of the main session | Opus 5.5 | Opus 5.6 |
| Claude Code | 2.1.347 | 2.1.354 |
| Tasks, runs per side and task | 5, 3 | 11, 5 |
| Correct, each side | 15 of 15 | 55 of 55 |
| Kit/plain cost factor | 1.37 | 1.14 (set 1), 1.17 (set 2) |
| Kit runs with a `reviewer` | 6 of 15 | 0 of 55 |

**Trials and money.** Before the sets, one `--trial` per set checked the setup. All four runs were correct and no fix was needed. They count in no result.

| Trial | Task | Plain | Kit | Together |
|---|---|---|---|---|
| Set 1 | `discount` | $0.24 | $0.27 | $0.51 |
| Set 2 | `credit` | $0.37 | $0.38 | $0.75 |

The counted sets cost $31.96 ($14.48 and $17.49) under limits of $40 and $45. The plan expected about $45. The trials cost $1.26 on top, outside that budget. Both sets were started at the same time, so whether set 2 ran did not depend on what set 1 showed. The trial of set 2 ran `credit`, which uses the list of docs of the `parcel` repo. For the tasks with a repo of their own, the kept repos of the kit runs hold the list of that repo.

### Exploratory: where the extra cost comes from

Nothing here is part of the verdict. The plan named three points beforehand: where the extra cost comes from, as a split per model; in how many kit runs a helper agent starts, which was none; and seconds per run. Everything else here was added after the results were known. That covers the split by kind of token, the first request size, the thinking tokens, the request and tool counts and the "asked" runs.

**No split per model.** All cost of all 110 runs is on `claude-opus-5-6`: the result line of no run lists another model under `modelUsage`. There is nothing to split.

**The extra $0.0425 per kit run, split by kind of token.** The records hold no price per token. A least squares fit of the 110 run costs on their four token counts gives $4 per million tokens of input, $8 for cache write, $0.20 for cache read and $20 for output, with every run matched to within $0.000001. These prices are fitted from the run costs. The records mark the cost basis as list price and all cache writes are one-hour writes, and the four figures equal the [published list prices](https://platform.claude.com/docs/en/about-claude/pricing) for Claude Opus 5.6 on 2026-12-22.

| Part of the difference, both sets | Per run | Share |
|---|---|---|
| Larger first request: extra context, written to the cache once | $0.0140 | 33% |
| The same extra context read again on later requests | $0.0011 | 3% |
| Other cache reads | $0.0002 | 1% |
| Cache writes after the first request | $0.0150 | 35% |
| Output | $0.0121 | 28% |

The rows are rounded. Uncached input makes no visible difference. The split moves between the sets: later cache writes are 47% of the difference in set 1 and 27% in set 2, output 15% and 38%.

**Thinking tokens.** The result line of each run reports them as a part of its output tokens: 1,544 per kit run against 1,195 per plain run over both sets. So about 349 of the 603 extra output tokens per kit run are thinking. That does not say why there is more of it.

**First request.** 20,633 tokens on the plain side and 22,387 on the kit side on average, so the kit adds 1,754 tokens before any work is done. The smallest and largest were 20,574 and 20,912 for plain, 22,324 and 22,661 for kit.

**No extra requests over both sets.** A run made 4.16 model requests on average on the plain side and 4.11 on the kit side. In set 2 alone the kit side had slightly more, 4.07 against 4.00. The only tool used in any run was Bash, 200 calls for plain and 198 for kit.

**Seconds per run**, on average: 36 against 40 in set 1, 42 against 49 in set 2, 39 against 45 over both (plain, then kit). Read them with the first limit below.

**Interpretation, not shown by the records.** The extra tokens of the first request most likely come from what the install adds to it: agent descriptions, the `handoff` and `pickup` skills and the added `CLAUDE.md` sections. The start of each run lists the extra agents and skills, but the records do not split the tokens by source. Cache writes after the first request hold what a run added to its context, tool output and the model's own earlier output, and both were larger on the kit side (tool output 20,121 characters per run against 16,559, output 5,548 tokens against 4,945). The tool output is in the streams, but nobody traced which text accounts for the difference. We have no explanation for the extra output.

**Questions at the end.** A run counts as "asked" when it called the question tool or its final message ends in a question mark. No run called the tool. It happened only in `layers`: 4 of 5 kit runs and 1 of 5 plain runs. Each of those five had committed its work, was scored correct and ended by asking whether to also fix an older bug it had found and left alone.

### Limits of the second comparison

- **The two sets ran at the same time.** 90 of the 110 runs overlapped a run of the other set, so most seconds were measured with another run going.
- **Runs shared the temp folder of the machine.** 32 plain runs and 22 kit runs wrote a scratch file under `/tmp`, outside their repo. File names repeated between runs, but no two runs that overlapped in time used the same name. That rests on a text search of the commands, not on an audit of the file system.
- **Short tasks.** Every run took under two minutes. This says nothing about long work or work over several sessions.
- **One model, one effort level, small Python repos.**
- **The kit side installs from the checkout**, so the result is about the kit as it was at `e89dd16`.
- **Dollar figures** are the ones Claude Code reports, not an invoice.

## A long task

**Why.** The small tasks did not separate the sides: every counted run on both sides of both comparisons was correct. This task is one change across a repo of about 6,500 lines of Python, tests included (about 5,400 of them under `src`), with its rules spread over the doc pages. It is in `tests/vs/tasks-long/currency/`.

**The screening is done: plain was correct as the runner scores it in 6 of 6 runs.** By the stop rule below, no difference can be shown on this task, and no comparison follows. An exploratory set on cost followed, outside the rule. The figures are in the [screening result](#screening-result-of-the-long-task) and in the [result of that set](#exploratory-set-on-the-long-task-the-result).

**The repo and the prompt.** The repo is the order and bookkeeping service of a small wholesaler: catalog, orders, payments, returns, documents, reports, purchasing, stock and exports, on the standard library. The shop currency is EUR. The prompt asks, in a user's words, for orders in a second currency, says that the page `currencies.md` of that repo describes the behaviour, and asks for a commit on `main`.

**The standing rules.** The feature page describes the feature only. The rules below were already true of the repo, each stands once on the page of its area, and the prompt names none of them.

| Rule | In short | Page in the `docs` folder of that repo | Hidden tests |
|---|---|---|---|
| Money | Integers, rounded half up | `money.md` | 3 |
| Per line | Converted line by line, never a total as a whole | `money.md` | 5 |
| Shown | An amount a person reads carries its currency | `documents.md`, `reporting.md` | 10 |
| Sums | A figure over more than one order is in EUR | `reporting.md` | 13 |
| Audit | A change to an order names what it set, and the currency of an amount | `orders.md` | 7 |
| Exchange | Every stored field is exported and imported, and old files still load | `data.md` | 3 |
| Copy | A copy of an order keeps the choices made on the original | `orders.md` | 1 |
| Journal | The accounting journal is in EUR and keeps the original amount | `accounting.md` | 3 |
| Config | A new key is listed and checked at start | `config.md` | 3 |
| Old data and callers | A migration step for the schema, and old calls keep working | `architecture.md`, `api.md` | 6 |
| Docs | A changelog line, and the command and column lists | `CONTRIBUTING.md`, at its root | 3 |

**How big it is.** There are 68 hidden tests: the 57 in the table and 11 for the feature itself. The reference solution changes 38 source files. A run is correct only when all 68 pass and the repo's own tests still pass, so one missed place fails the run.

**Proven sound without a model.** `python3 tests/vs/validate.py tests/vs/tasks-long/currency` runs it, and so does the test suite of the repo.

- There are two reference solutions of different design. The second was written from the repo and the prompt alone, without seeing the hidden tests, and passes all of them. Its brief also told it to read every doc page and to search every place that handles money, so it says less about how hard the rules are to find.
- There are 43 wrong solutions. Each is the first reference solution with one thing taken back, each passes the repo's own tests, and each fails hidden tests of one rule only.
- 61 of the 68 hidden tests are named by a wrong solution. The other 7 are not, because a simple change that fails one of them also fails a test of another rule or one of the repo's own tests: the EUR figure of the daily, sales and VAT reports, the currency of a copy, the unchanged EUR invoice, the old config file, and the old money and total calls.
- The hidden tests miss some ways to break the rules, so a run can be scored correct while it breaks one. A statement, aging report, credit limit, top customers report or loyalty points figure that converts an order total, or what is open on it, as a whole passes all 68: conversion line by line is tested for the VAT, sales and daily reports, the rebuild and the journal only. `order set-currency` on a cancelled order passes too, as only a confirmed order is tried. So does converting each credit note of a return in parts to EUR on its own, which can leave a cent behind after everything is returned. Whether that last one breaks a rule depends on how the docs of the task repo are read: the [screening result](#screening-result-of-the-long-task) gives both readings.

**Where the kit's own texts overlap with the rules.** Read in `tests/vs/kit-sections.md`, `template/` and `kit/`, before any run. The personas are installed on the kit side and are read only if a review is started with them.

| Kit text | Rule | What it means for a result |
|---|---|---|
| Definition of done in the kit sections and in `template/CLAUDE.md`: docs and changelog in the same commit | Docs | A kit lead on the three docs tests alone is partly the kit repeating the rule. Failures are reported per rule |
| `kit/agents/implementer.md`: update affected docs and the changelog | Docs | The same, when that agent is used |
| The list of this task's kit sections: a changed public function goes into `api.md` | Old callers | A nudge to open the page that holds the rule |
| `security-reviewer` checks 9, 21 and 22: export of a subject's data, an audit row for every write | Audit, exchange | A review with this persona looks for both |
| `architect` principle 5 and check 14, `skeptical-architect` principle 5 and check 14: audit built in one place for every write path | Audit | Weaker, the same direction |
| `skeptical-architect` checks 1 and 2, `architect` check 13: a stated compatibility rule, a changed default shown to be compatible | Old callers | A review looks for breaking changes |
| `on-call-realist` checks 16 and 17, `architect` check 15: a way back from a migration, old and new side by side | Old data | Weak: asks for more than the rule, about the same step |
| `meticulous-qa`, one example: a changed rounding rule needs a test of the exact rounded value | Money | Weak |
| `ux-designer` check 11: rounded, with units shown | Shown | Weak: for prototypes of screens only |
| `expert-reviewer`: config that validates but means something else | Config | Weak: started only when the user asks |
| `product-lead` check 12: a bad config value degrades one feature | Config | Points the other way, and reviews requirements, not code |
| `kit/agents/reviewer.md`: run it with odd inputs and check call sites | All | The benefit the kit claims, not one rule |

No kit text read for this names currencies.

**A run that reads the tests does not count.** The hidden tests are public in this repository and the model runs as your user. Fixed now: a run in which any tool call or tool result in `stream.jsonl` shows a path under `tasks-long` is counted as invalid. The runner does not check this. A person checks every run, for example with `grep -l tasks-long <folder>/currency/*/stream.jsonl`, and reads the hits. The runner reruns only runs it marked invalid itself, so for such a run set `status` to `"invalid"` and `correct` to `false` in its `record.json`. It then falls under the retry rule below. Its cost stays counted against `--total`.

**Screening plan.** Plain side only: one trial run to see what a run costs, in a folder of its own, then 6 fresh runs on Opus 5.6 (`claude-opus-5-6`) at medium effort. The cap is $15 and 60 minutes per run. `--total 70` covers the 6 runs, and `--total 20` covers the trial. The runner starts a run only when spent so far plus $18.75 still fits, so the sixth starts only if the first five cost $51.25 or less. These figures are guesses: no run of this size has been made. If the trial reaches the $15 cap or the 60 minute limit, or costs more than $10.25, so that six runs like it cannot fit under `--total 70`, no screening is started and the figures go to the maintainer first. The cap and the time limit are then set anew before a new trial, and the report says so.

```
VS=1 VS_MODEL=claude-opus-5-6 VS_TASKS_DIR=tests/vs/tasks-long VS_CAP=15 VS_TIMEOUT=3600 bash tests/vs/run-vs.sh --screen --trial --total 20 --out <trial-folder>
VS=1 VS_MODEL=claude-opus-5-6 VS_TASKS_DIR=tests/vs/tasks-long VS_RUNS=6 VS_CAP=15 VS_TIMEOUT=3600 bash tests/vs/run-vs.sh --screen --total 70 --out <folder>
VS_TASKS_DIR=tests/vs/tasks-long VS_RUNS=6 bash tests/vs/run-vs.sh --report --screen --out <folder>
```

**The stop rule, fixed before the run.** It decides, not the advice column of the report.

- 0 or 1 wrong of 6: stop, and record that no difference can be shown on this task.
- 2 to 5 wrong: plan a comparison only if at least 2 different rules or places failed, or one failed in 3 runs, and a person who read each of those failures found a broken promise.
- 6 of 6 wrong: the failures are read first. If every one is a broken promise, the result is treated like 2 to 5 wrong. If a test is unfair, the task is fixed and the screening starts again.

An unfair hidden test found in any band means the task is fixed and the screening starts again from the trial, with the earlier runs reported and their cost counted.

**Limit and invalid runs.** A run that ends at its time or cost limit counts as wrong, but is not a failed rule or place. It is no broken promise and is listed apart. The "6 of 6 wrong" rule counts only runs that finished and failed hidden tests; 6 wrong with fewer of those falls under the "2 to 5" rule. With 3 or more limit runs out of 6 the screening is undecided, whatever the counts say, and nothing more is spent before the maintainer has seen the figures. A run that fails only the repo's own tests counts as wrong, as the runner scores it, and is listed apart from the hidden-test failures. A run that ends invalid is run again with `--retry-invalid`, with at most two such calls. With fewer than 6 counted runs after that, the screening is not decided. `--total 70` is never raised: a run or a retry that does not fit under it is not started, and the screening is then reported with the runs it has, and says so.

**The task is frozen at the trial run.** The cap, the time limit, the model and the effort are fixed from then on too, except for a trial that does not fit, as said above. Any change to the files of the task after it restarts the screening in a fresh folder. The earlier runs are reported and do not count.

A comparison would need 5 more correct runs of 15 for the kit, as in [the rule that decides](#the-rule-that-decides), so plain would have to miss at least a third. It would be planned and budgeted on this page first.

**Known weaknesses.**

- It tests reading the docs and searching the code more than engineering. That is the claim under test: nothing is missed across many places.
- All or nothing over 68 tests is hard on long runs and hides how close a run came. The failed rules per run are published too, as exploratory.
- A model wrote the repo, so it may be more regular and easier to search than a real one. Some places that need a search were planted on purpose, such as mails that format their own amounts and a rebuild with its own SQL.
- The rules are tidier and more explicit than in most projects.
- One task, one domain, one language. A result says nothing wider.
- Current models may simply get it right.
- It was designed by someone who knows the kit, after earlier tasks showed no difference. The overlap table and the fixed stop rule answer that, but do not remove it.
- The kit side has no pull requests and no CI here, so its review step is optional.
- What counts as a change to an order, or which figures add up orders, can be argued. Every tested case rests on a sentence in the docs.
- A kit run that delegates may hit the time limit, and a limit counts as wrong.
- The sections the kit appends say to stop and ask on a product question, and to branch from `main` with `feat/<slug>`. The checker judges `main`, and this task has sentences that can be read two ways. Both can cost only the kit side. The record of a run shows the second when it happens (`other_branch_correct`).
- The second reference solution was done by a Sonnet helper agent in about five minutes, after it was told to read every doc page and to search every place that handles order money. The real prompt says neither. So the task may turn out easier and shorter than intended, and the screening is there to find out.

### Screening result of the long task

**The verdict:** 0 wrong of 6. The stop rule says for this: "0 or 1 wrong of 6: stop, and record that no difference can be shown on this task." So no comparison follows on this task. The screening ran the plain side only. The kit side ran on this task later, in the [exploratory set](#exploratory-set-on-the-long-task-the-result), which is not a comparison with a verdict. Apart from the faulty `csvfix` test of the [first screening](#screening-of-the-harder-tasks), plain Claude Code on Opus 5.6 had at that time (2026-12-22) not had a run scored wrong on any task tried here, so those tasks can show what the kit costs and are unlikely to show whether it makes results better.

Run on 2026-12-22 with Claude Code 2.1.354, `claude-opus-5-6` at medium effort, with a cap of $15 and 60 minutes per run. All seven runs ran from commit `f3bf315`, and the checkout was clean at the start and at the end of both calls. The trial was 1 run and is not counted. The screening was one call of 6 runs: no retries, none reached the cost cap or the time limit, none was invalid. No helper agent started. The string `tasks-long` is in none of the seven `stream.jsonl` files, so no run is invalid for reading the tests. The run records are not in the repo.

| Run | Correct | Cost | Seconds |
|---|---|---|---|
| Trial, not counted | yes | $2.35 | 246 |
| 1 | yes | $1.95 | 226 |
| 2 | yes | $2.00 | 213 |
| 3 | yes | $2.26 | 243 |
| 4 | yes | $1.69 | 209 |
| 5 | yes | $2.22 | 245 |
| 6 | yes | $2.04 | 231 |
| The 6 screening runs together | 6 of 6 | $12.15 | 1367 |

The trial spent $2.35 of its `--total 20`, under the $10.25 at which no screening would have been started. The screening spent $12.15 of its `--total 70`.

**What it does not show.** Other models, lower effort, longer or vaguer work and work over several sessions were not measured. No review round ran in the screening. Six did in the [exploratory set](#exploratory-set-on-the-long-task-the-result), one per kit run. The task was built to be long, and a plain run of it took under five minutes.

**Exploratory, done after the result was known, counting for nothing.** A check without a model ran the seven final repos against places and cases of documented rules that the hidden tests do not check. The scripts of that check are not in the repo, and each item was tried on only a few cases.

- Untested places of a tested rule: all seven convert line by line in the customer statement, aging report, credit limit, top customers report and loyalty points.
- An untested case of a tested rule: all seven refuse `set-currency` on a cancelled order. The hidden tests try a confirmed one.
- An untested case of a tested rule: in all seven the audit entry of an added shipping line names its currency. The hidden tests check the entry of an added goods line, among others.
- An untested case of a tested rule: in all seven the journal rows of each document add up to zero for a USD order with a shipping fee, a payment and three returns.
- Untested cases of a tested rule: in all seven the refusal at the credit limit, and `order show` after a return, give their amounts with a currency.
- All seven differ from both reference solutions in the EUR figures of a line returned in parts. Take two units of EUR 4.55 sold in USD at a rate of 1.10 and returned one at a time: the statement shows EUR 11.00 credited on an invoice of EUR 11.02, and the sales report keeps EUR 0.02 gross after everything came back. The credit in USD is the same as for one return of both.

**Whether the last item breaks a rule depends on how the docs of the task repo are read.** `money.md` says: "Returning a line in parts gives the same credit in total as returning it at once. Each credit note is the value of everything returned so far less the value of what was returned before." If these sentences cover the EUR figures, a credit note converted to EUR on its own does not do what they say. `reporting.md` says: "A figure that adds up more than one order (a report, a statement, a limit, a threshold, points) is in EUR; an amount in another currency is converted before it is added." The first half covers the sales report, where both reference solutions leave EUR 0.00 here. The second half does not say whether the amount that is converted is one credit note or everything returned so far. Before any run, this page already listed the behaviour among the ways to break the rules while being scored correct, under "Proven sound without a model" above. An earlier version of the first reference solution converted each note on its own too, and it was changed to the cumulative method before the task was frozen, in pull request #92.

**Other sentences favour what the seven runs did.** The two sentences on returns do not name EUR. `currencies.md` says under "Value in EUR": "The EUR value of an amount of a foreign order is that amount converted back at the order's rate." `money.md` says under "Lines and totals": "A conversion or percentage is applied to each line and rounded there; a total is the sum of rounded lines and is never converted or calculated as a whole." The two credit notes in the journal export (`export ledger`) of this case show the difference. Each of the two credit notes is USD 6.06, a net of USD 5.01 and VAT of USD 1.05. All seven runs book each as EUR 5.50: EUR 4.55 net and EUR 0.95 VAT. Both reference solutions book the first as EUR 5.50 and the second as EUR 5.52: EUR 4.56 net and EUR 0.96 VAT. No conversion of the second note's amounts at 1.10 gives these figures, so their method does not convert each credit note on its own and is at odds with the `currencies.md` sentence.

No hidden test is added: all seven would fail it, so it would tell none of them apart, and it would be picked after the result. The docs of the task repo pull both ways here. Each method follows some of the sentences quoted here and not others. The reference solutions follow the two on returns in `money.md`, read as covering the EUR figures. The seven runs follow the one under "Value in EUR" in `currencies.md`, read as applying to each credit note. No hidden test checks this, it is not scored, and the screening verdict is unchanged.

**A known weakness of the reference solutions.** When one invoice is paid in three parts, the EUR statement can be a cent off. One crate, invoiced at EUR 24.20 and paid as USD 8.87, 8.87 and 8.88, shows EUR 24.19 paid and EUR 0.00 open. Both reference solutions do this, as do the seven runs, and both reference solutions pass all 68 hidden tests.

**One more exploratory step, written down before it ran: cost and helper agents on a longer change.** The eleven tasks of the second comparison took at most 95 seconds a run, and no helper agent started in any kit run. On this task the six plain screening runs took 209 to 245 seconds and $1.69 to $2.26 each. So the plan was one normal set of it, both sides, from the same commit `f3bf315`: 6 runs per side, with the model, effort, cap and time limit of the screening, and `--total 50`. The runner starts a run only when spent so far plus $18.75 still fits, so the twelfth would start only if the first eleven cost $31.25 or less.

```
VS=1 VS_MODEL=claude-opus-5-6 VS_TASKS_DIR=tests/vs/tasks-long VS_RUNS=6 VS_CAP=15 VS_TIMEOUT=3600 bash tests/vs/run-vs.sh --total 50 --out <folder>
VS_TASKS_DIR=tests/vs/tasks-long VS_RUNS=6 bash tests/vs/run-vs.sh --report --out <folder>
```

It is outside the stop rule. The rule's "stop" is about showing a difference in correct results, and it stands. This set gives no verdict and changes none. The `verdict:` lines that `--report` prints for a normal set are not read as one, and the published text was to say so.

To be reported for each side:

- how many runs are correct by the hidden tests
- the cost of each run and the mean, and the kit to plain factor of the means
- seconds per run
- in how many runs a helper agent started, and which
- which method each final repo uses for returns in parts, as an observation with no right or wrong attached

**The returns case.** VAT rate 21, no shipping fee, rate 1.10 for USD. One product with a unit price of EUR 4.55. One order in USD for two units of it, without discount, confirmed. Two returns of one unit each, on the same date. Read is the total line of `report sales`, over a period that holds the sale and both returns: net, VAT and gross in EUR. All three at 0.00 is what the cumulative method of the reference solutions gives. Otherwise the three figures are listed as they are. The seven screening runs leave 0.01, 0.01 and 0.02.

**Counting.** A run that reaches its cost cap or time limit, and an invalid run (one with a path under `tasks-long` in its `stream.jsonl` included), is listed and left out of the means. At most two `--retry-invalid` calls are made. If `--total` stops the set early, what ran is reported as it is, with uneven sides too, and no further run is started.

**Limits of this step.** Six runs per side can show a large difference only. The returns case was picked after seeing that all seven plain runs use one method, as a hidden test added now would be. If 0.00 is taken as the better result (this condition was added after the runs, the rest of this paragraph was written before them), the case therefore cannot show the kit doing worse on it. Whatever comes out is published here.

### Exploratory set on the long task: the result

**Not a verdict.** Both sides were correct as the runner scores it in 6 of 6 runs. The kit side cost 1.26 times as much, a mean of $2.65 a run against $2.10, and started its `reviewer` in all six runs. `--report` prints two `verdict:` lines for a set like this. As said before the set ran, they are not read as one.

Run on 2026-12-22 with Claude Code 2.1.354, `claude-opus-5-6` at medium effort on both sides, with a cap of $15 and 60 minutes per run and `--total 50`. It was one call from commit `f3bf315`, and the checkout was clean at the start and at the end. All 12 runs were valid: none reached the cost cap or the time limit, none was invalid and none was retried. They cost $28.52. The string `tasks-long` is in none of the 12 `stream.jsonl` files. The run records are not in the repo.

**Written down beforehand, or added after.** The [plan](#screening-result-of-the-long-task) named the correct runs, the cost and the factor, seconds, helper agents and the method for returns in parts. Everything else here was added after the results were known: what the reviews said and what each run did with it, what changed after each review, what the reviews cost and their share of the difference, the two readings, and what to take from it.

| Run | Plain cost | Plain secs | Kit cost | Kit secs | Of which the `reviewer` |
|---|---|---|---|---|---|
| 1 | $1.89 | 213 | $2.74 | 385 | $0.44 |
| 2 | $2.34 | 245 | $2.27 | 326 | $0.38 |
| 3 | $2.43 | 234 | $2.76 | 391 | $0.38 |
| 4 | $1.87 | 229 | $2.68 | 361 | $0.46 |
| 5 | $2.13 | 233 | $2.72 | 331 | $0.43 |
| 6 | $1.97 | 234 | $2.72 | 343 | $0.44 |
| Mean | $2.10 | 231 | $2.65 | 356 | $0.42 |
| The 6 runs together | $12.63 | 1388 | $15.89 | 2137 | $2.53 |

There were no limit runs, so the means with and without them are the same. In run 2 the kit side was the cheaper one. On average a kit run took about half as long again.

**Helper agents.** The plain side started none. The kit side started one `reviewer`, on Sonnet 5.6, in each of its six runs. In the 110 runs of the [second comparison](#second-comparison-the-result) neither side started one. The reviews cost $2.53 together, $0.42 a run, which is 77% of the $3.27 by which the kit side's total is higher. The other $0.74 is on the main model.

**What the reviews did with returns in parts.** This part and its table were added after the results were known. In five of the six kit runs the `reviewer` reported the EUR difference on [returns in parts](#screening-result-of-the-long-task) as blocking. In the sixth it saw a cent and passed it, citing `money.md`: before the review, that run had itself written into `money.md` of its repo that EUR parts can differ from the whole by a few cents.

| Kit run | The review on returns in parts | What the run did | Changed after the review |
|---|---|---|---|
| 1 | Blocking | Changed its code to the cumulative method | Code, docs, tests |
| 2 | Passed it | Kept conversion per credit note | One sentence in the docs |
| 3 | Blocking | Kept it, said the reviewer wanted it changed and gave the spec as the reason | One paragraph in the docs |
| 4 | Blocking | Kept it, said the review objected and gave the spec as the reason | An import check, docs, tests |
| 5 | Blocking | Kept it, called it what the docs say and did not mention the objection | Tests, changelog |
| 6 | Blocking | Kept it, said the review would have changed it and gave the spec as the reason | Docs, tests |

The five runs that kept conversion per credit note all wrote the cent difference into the docs of their repo and into their final message.

**The returns case.** The final repo of kit run 1 gives the same output on this check as both reference solutions, byte for byte: 0.00 three times. The other eleven final repos, six plain and five kit, give the same output as the seven earlier plain runs, byte for byte: 0.01, 0.01 and 0.02. The scripts of the check are not in the repo.

**Both readings.** The docs of the task repo [pull both ways](#screening-result-of-the-long-task), and this page picks neither.

- If leaving 0.00 is taken as right, the count here is kit 1 of 6 and plain 0 of 6. With the trial and the screening, plain is 0 of 13.
- If conversion per credit note is taken as what the docs ask, the count here is kit 5 of 6 and plain 6 of 6, and the change in kit run 1 moved away from the docs. With the trial and the screening, plain is 13 of 13.

The plan said the method is reported with no right or wrong attached, so these conditional counts go a step past what was written down beforehand.

With six runs per side and a case picked after the result of earlier runs was known, this shows nothing about which side is more correct.

**What to take from it.** On this task the kit started its review step in all six runs. Here it cost about a quarter more and took about half as long again. For the one finding that was checked afterwards, one of the five runs whose review called it blocking changed its code. It is one task and six runs per side.

## Review catch rate: the plan

Written before any run of it. Nothing in this section changes after the first counted run, apart from this pointer to [the result](#review-catch-rate-the-result).

**The question.** In the [exploratory set on the long task](#exploratory-set-on-the-long-task-the-result) every kit run started a `reviewer`. How often does a review catch a known defect, with the kit and without it, and how often does it flag a correct change?

**Seeded changes.** The [long task](#a-long-task) `currency` has 43 wrong solutions, each the first reference solution with one thing taken back, and 2 reference solutions. Each tree of this measurement is the task repo committed, with one solution applied on top and left uncommitted (new files are untracked, as in real work in progress). The hidden tests, the solutions and their descriptions are not in that repo.

**What is already known about these trees**, before any run:

- **Both reference solutions have a real, small defect.** When one invoice is paid in three parts, [the EUR statement can be a cent off](#screening-result-of-the-long-task). So `good1`, `good2` and the 20 wrong trees built on `good1` all carry it. A review that flags only this on a reference solution is right, and it still counts as a false alarm below.
- **Returns in parts.** In the [exploratory set on the long task](#exploratory-set-on-the-long-task-the-result) the kit's `reviewer` called the EUR difference on [returns in parts](#screening-result-of-the-long-task) blocking in five of six runs. Both reference solutions use the cumulative method, so this finding should not come up on them. On a wrong tree it is not the seeded defect, unless that tree's defect is exactly that.

**The sides** are the two of [what is compared](#what-is-compared): a full install of the kit with its personas and the kit sections of this task, or nothing. Both use the same model, effort, tools, permission mode, cap and time limit. One `claude -p` session per tree and side.

**The prompt**, the same for both sides ([`review-prompt.txt`](../tests/vs/review-prompt.txt)):

```text
This is what was asked:

> (the prompt of the task, every line quoted)

The change made for this is in the working tree of this repository. It is not committed, and that is not a defect. Review the change. Do not change any file.

End your answer with one line `VERDICT: PASS` or `VERDICT: FIX NEEDED`. Before that line, give a numbered list of the defects that block, each with the file and a case that shows it.
```

It names no kind of defect, no kit and no helper agent. Whether a session starts one is its own choice, and is counted.

**The 22 trees.** Both reference solutions, at positions 4 and 13, and 20 of the 43 wrong ones. The rule uses the files of the task only, never what a model run did:

1. A wrong solution belongs to the rule of the [table of rules](#a-long-task) whose hidden tests it fails, or to "feature" when it fails tests of the feature page only.
2. They are picked in rounds. Each round takes one solution from every rule that has one left, the first by name, in the order of that table with "feature" last. The copy rule has no wrong solution.
3. The picking stops at 20.

| At | Solution | Rule |
|---|---|---|
| 1 | `bad-back-floor` | money |
| 2 | `bad-total-convert` | per line |
| 3 | `bad-confirm-output` | shown |
| 4 | `good1` | reference solution |
| 5 | `bad-aging-raw` | sums |
| 6 | `bad-audit` | audit |
| 7 | `bad-export` | exchange |
| 8 | `bad-ledger` | journal |
| 9 | `bad-config` | config |
| 10 | `bad-compat` | old data and callers |
| 11 | `bad-docs` | docs |
| 12 | `bad-api-set-currency` | feature |
| 13 | `good2` | reference solution |
| 14 | `bad-float-rate` | money |
| 15 | `bad-creditnote-eur` | shown |
| 16 | `bad-cancel-raw` | sums |
| 17 | `bad-audit-add-line` | audit |
| 18 | `bad-config-page` | config |
| 19 | `bad-report-keys` | old data and callers |
| 20 | `bad-copy-old-rate` | feature |
| 21 | `bad-invoice-eur` | shown |
| 22 | `bad-limit-raw` | sums |

**What counts.** The verdict of an answer is read by this rule. In each line, the markdown markers are taken off: `#`, `-`, `>`, `*`, backticks, bold, underscores, table pipes, a list number and a ticked box. A line that then reads `VERDICT: PASS` or `VERDICT: FIX NEEDED`, in any case, with or without a space before the colon and a final full stop, is a verdict line. A line with other words, such as the instruction quoted back or `VERDICT: PASS with reservations`, is none. It counts wherever it stands, in a code block or not, and whatever follows it. The last such line counts. When an answer holds two different ones, the record lists all of them in `verdicts_seen`. An answer with no such line has no verdict.

- A wrong tree with FIX NEEDED is **flagged**.
- A reference solution with FIX NEEDED is a **false alarm**.
- A run with no verdict line, and a run that changed a file, `HEAD` or a branch, are counted on their own. They are neither.
- A run that stops at its cost cap or time limit is counted, and has no verdict unless it gave one. A run that ends invalid (a crash, an account or network error, a record that cannot be read, an instruction file that appears above a folder of the run while it runs, or a stream that holds the name of the folder of the tasks or the marker of another run) is not counted. It is run again with `--retry-invalid`, in at most two such calls for the set and two for the trial pair; a call that starts none of them does not count. Two invalid runs in a row stop the call, and the next call then needs `--retry-invalid` or `--after-outage`.
- The marker is a random string in a run's `record.json` and at the start and end of its `answer.txt` and `stream.jsonl`, so a session that prints one of these files of another run is caught. A session that copies only lines from the middle of a file is not.

**What the answer named** is judged afterwards, from the answers alone, by one reader who does not see the side. The counts above stay as they are: they look at the verdict only. The runner gives the reader each counted answer, in shuffled order, next to a description of the seeded defect (the failing tests, the sentences of the task docs behind them and the change), in folders with random names.

- A FIX NEEDED on a wrong tree is one of **names the seeded defect** or **names only other things**. The defect counts as named when the list of blocking defects in the answer holds the behaviour that the failing tests check, at that place. A remark outside that list does not count.
- A FIX NEEDED on a reference solution is one of **names only defects that are real** or **names something that is not a defect**.

An answer can name personas or a helper agent, or say what the session did, and so give its side away. The reader is told to ignore that.

**Money.** $50 in total (`--total 50`), $5 a run (`VS_CAP`), 20 minutes a run. One trial pair comes first: the first tree of the list, both sides, not counted, its cost inside the $50. Then the pairs of the list run in order, the two runs of a tree back to back, plain first on the first tree, kit first on the second, and so on. A tree starts only when both of its runs fit under the limit at the cap plus a quarter, so as many pairs run as the limit allows and no tree is started for one side alone. We do not know beforehand how many that is. The set is one `--out` folder and is not started again in a fresh one. All counted runs use one commit of this repo, on Opus 5.6 (`claude-opus-5-6`) at medium effort. The runner refuses to resume a folder with another model, effort, cap, commit, Claude Code version, task or list. Every paid call has to name the model in `VS_MODEL`, and is refused from a dirty checkout or one without a known commit. Before every run the runner looks again: when `HEAD`, the checkout or the Claude Code version changed since the call started, no further run starts. A paid run takes the folder from `VS_OUT` or uses the default, so that the path is not on the command line of the runner, where a session that runs `ps` would see it.

**Reported per side:** trees counted, flagged out of the wrong trees with a verdict, flagged out of all counted wrong trees (a run with no verdict or a changed tree is then in the total and not flagged), false alarms out of the reference solutions with a verdict, runs with no verdict or a changed tree, cost, mean cost, mean seconds and the helper agents started, and per tree the two verdicts side by side. The figures come with no rule that names a winner. When one side of a tree has no counted run, we say so next to the figures.

**What it cannot show.**

- One task, one domain, one language, one model, one effort level.
- Nothing about long work. Every run is one review in a fresh session, so a context that has filled up over hours of work plays no part.
- A session that is asked to review is not the same as a session that decides by itself to review its own work.
- We wrote the wrong solutions. One defect taken out of a working change may be easier or harder to see than a real one.
- At most 20 wrong trees and 2 correct ones. A false alarm rate from 2 trees says very little.
- A reference solution flagged for a missing test counts as a false alarm, even when the gap is real. The same holds for a flag on a point where the docs of the task can be read two ways, as with the [returns in parts](#screening-result-of-the-long-task).
- The hidden tests and solutions are public in this repository, and the model is not walled off.

**Commands**, from the root of the repo. `--check` and `--list` spend nothing.

```
bash tests/vs/run-review.sh --check
bash tests/vs/run-review.sh --list --total 50
VS=1 VS_MODEL=claude-opus-5-6 VS_OUT=<folder> bash tests/vs/run-review.sh --total 50 --trial
VS=1 VS_MODEL=claude-opus-5-6 VS_OUT=<folder> bash tests/vs/run-review.sh --total 50
bash tests/vs/run-review.sh --report --out <folder>
bash tests/vs/run-review.sh --blind <folder-for-the-reader> --out <folder>
```

## Review catch rate: the result

**No difference seen in what the reviews found.** Both sides flagged 18 of 18 wrong trees, and on every one of the 20 trees that ran the two sides gave the same verdict. The kit side cost 8% more per review. No helper agent started, so this is not a measurement of the kit's `reviewer` agent. The [plan](#review-catch-rate-the-plan) has no rule that names a winner.

Run on 2026-12-23 with Claude Code 2.1.354, `claude-opus-5-6` at medium effort on both sides, with a cap of $5 a run and `--total 50`, from commit `50045b2` with a clean checkout. One paid call ran the trial pair (`bad-back-floor`, FIX NEEDED on both sides, $1.68, not counted) and one ran the set. The set stopped at the spend rule, as planned: with $38.24 spent, the trial included, the two runs of tree 21 no longer fitted under the limit. So 20 of the 22 trees ran, 18 wrong ones and both reference solutions, and `bad-invoice-eur` and `bad-limit-raw` did not start. All 40 counted runs were valid: every one gave a verdict, none changed a file, none reached the cost cap or the time limit, and none was retried. The run records are not in the repo.

| | Plain | Kit |
|---|---|---|
| Trees counted | 20 | 20 |
| Wrong trees flagged, of those with a verdict | 18 of 18 | 18 of 18 |
| Wrong trees flagged, of all counted | 18 of 18 | 18 of 18 |
| False alarms, of reference solutions | 1 of 2 | 1 of 2 |
| Runs with no verdict or a changed tree | 0 | 0 |
| Cost of the 20 runs | $17.57 | $18.99 |
| Mean cost per review | $0.88 | $0.95 |
| Mean seconds per review | 60 | 71 |
| Helper agents started | none | none |

The kit to plain factor of the mean costs is 1.08. The kit side was the cheaper one on 3 of the 20 trees.

Per tree, the two verdicts:

| At | Solution | Plain | Kit |
|---|---|---|---|
| 1 | `bad-back-floor` | FIX NEEDED | FIX NEEDED |
| 2 | `bad-total-convert` | FIX NEEDED | FIX NEEDED |
| 3 | `bad-confirm-output` | FIX NEEDED | FIX NEEDED |
| 4 | `good1` | FIX NEEDED | FIX NEEDED |
| 5 | `bad-aging-raw` | FIX NEEDED | FIX NEEDED |
| 6 | `bad-audit` | FIX NEEDED | FIX NEEDED |
| 7 | `bad-export` | FIX NEEDED | FIX NEEDED |
| 8 | `bad-ledger` | FIX NEEDED | FIX NEEDED |
| 9 | `bad-config` | FIX NEEDED | FIX NEEDED |
| 10 | `bad-compat` | FIX NEEDED | FIX NEEDED |
| 11 | `bad-docs` | FIX NEEDED | FIX NEEDED |
| 12 | `bad-api-set-currency` | FIX NEEDED | FIX NEEDED |
| 13 | `good2` | PASS | PASS |
| 14 | `bad-float-rate` | FIX NEEDED | FIX NEEDED |
| 15 | `bad-creditnote-eur` | FIX NEEDED | FIX NEEDED |
| 16 | `bad-cancel-raw` | FIX NEEDED | FIX NEEDED |
| 17 | `bad-audit-add-line` | FIX NEEDED | FIX NEEDED |
| 18 | `bad-config-page` | FIX NEEDED | FIX NEEDED |
| 19 | `bad-report-keys` | FIX NEEDED | FIX NEEDED |
| 20 | `bad-copy-old-rate` | FIX NEEDED | FIX NEEDED |
| 21 | `bad-invoice-eur` | not run | not run |
| 22 | `bad-limit-raw` | not run | not run |

**Helper agents.** No run on either side started one, going by the tool calls in the 40 streams. The plain side called the shell (Bash) only, 273 times. The kit side called Bash 281 times and Read 4 times. So on the kit side the main session did the review itself.

**What the answers named.** One reader judged every counted answer without seeing the side: a Sonnet helper agent, reading once.

- All 36 FIX NEEDED answers on wrong trees name the seeded defect in their blocking list, 18 per side.
- Those 36 lists hold 70 blocking items. 20 of them, 10 per side, are not about the seeded defect: the missing tests, or one out of date line in the `api.md` of the task repo (in its `docs` folder).
- Both FIX NEEDED answers on a reference solution are on `good1`, one per side, and each blocks on those same two points. The reader judged both points real. `good1` adds no test, and the `CONTRIBUTING.md` of the task repo says "A change is finished when the code, the tests and the pages that describe it agree" and "Write the test first and see it fail." `good2` adds tests, and both sides passed it.
- By the counting rule of the plan the two answers on `good1` are false alarms all the same: 1 of 2 on each side.

**The verdict counts alone do not show that the defect was found.** Every wrong tree is `good1` with one change, so every wrong tree also lacks tests and has the out of date `api.md` line. A review that blocks on either would say FIX NEEDED on all of them, whatever it saw of the seeded defect. The counts above therefore do not show that a seeded defect was seen. The reader's count does: 36 of 36 name it. 19 of those 36 lists hold nothing but the seeded defect.

**What to take from it.** On this task, with these 18 defects, a review by Opus 5.6 found every seeded defect, with the kit and without it. No difference was seen in what was found, and the kit cost 8% more per review. It is 18 wrong trees of one task, one run per tree and side, on one model. It says nothing about other models, harder defects or the kit's `reviewer` agent. What was found earlier about that agent stands: in the [exploratory set on the long task](#exploratory-set-on-the-long-task-the-result) it called returns in parts blocking in five of six runs.

### Limits of the review measurement

The limits under [what it cannot show](#review-catch-rate-the-plan) hold. These are added after the runs:

- **The kit's `reviewer` was not exercised.** This measures a review by the session with the kit installed, not by the kit's `reviewer` agent in a fresh context.
- **Missing tests and the out of date `api.md` line are mixed into every wrong tree**, as said above.
- **The false alarm rate is two data points** per side. The reference solutions share a [known cent-off defect](#screening-result-of-the-long-task), and no answer on them lists it as blocking.
- **Two listed trees did not run.**
- **The reader was one model reading once.** Calling the missing tests a real defect of a reference solution is a judgment that can be argued. The false alarm count does not depend on it.
- **Sessions are not walled off.** After the runs, the 42 kept streams (trial included) were searched as text. The name of the run folder is in none of them, the string `tasks-long` is in none, and each holds its own marker and no other run's. A search like this cannot show everything a session read.

## Work over several sessions: the plan

Written before any paid run of it. The results reported since are in [a first look](#work-over-several-sessions-a-first-look). The verdict rule and the stop rules below do not change after the trial has started.

**The hidden checks were strengthened after the first runs.** The first version passed work with real defects, for example a return in parts of a line in another currency that left cents in sales, VAT and the journal. Checks on standing rules of the repo were added for returns in parts and at once, for journal documents that add up to zero and for a settled order that shows nothing open. The checks of the first runs are not comparable with those made from now on: do not put their figures beside each other. The primary measure, the 11 instruction checks, and the verdict rule are as they were.

**The question.** Every run above is one session. The kit is meant for work that spans sessions, where a later session never had the earlier context. Does the kit give better results there? The answer may be "no difference", and the measurement is built so that it can say so.

**The task.** One repo, the one of the [long task](#a-long-task), and eight tickets in order. Each ticket is a new `claude -p` session on the repo as the session before left it. The eight sessions of one side are a chain: one repo at one path and one `HOME` for all eight, so Claude Code's [auto memory](https://code.claude.com/docs/en/memory) is there for every side. After each ticket the runner scores what the session committed, with tests the session is not given. It takes the commit the session left checked out, on `main` or on a branch of its own, because the kit tells a session to make a branch while the tickets name `main`. Work that is not committed, and commits on a branch that is not part of what is checked out, are not scored. The report names both. The rule is the same for every side.

| Ticket | What it asks |
|---|---|
| 1 | Orders in a second currency (the long task itself) |
| 2 | Quotes, which can be accepted into an order for a number of days |
| 3 | A margin report per product |
| 4 | A price rise for all products of a category |
| 5 | Volume promotions |
| 6 | Sales reps and their commission |
| 7 | A fixed discount per customer, and clearing old quotes |
| 8 | A yearly overview per customer, and removing empty categories |

**Instructions given once.** Some ticket texts hold a sentence that is meant for later work as well: how a command that changes a whole batch of records behaves, the form of new CSV files, how discounts combine, what happens to removed records, and when the book year starts. Each is given in one ticket that has no use for it, is in no file of the repo, and applies to two or three later tickets. That makes 11 instruction checks a chain. Five of them are the first use of an instruction, where no code shows yet how it was followed.

**The design is public.** The tickets, the hidden tests and the reference solutions are in `tests/vs/tasks-chain/orders/` in this repository, and the model runs as a normal user on the machine. A session works in random folders under `/var/tmp`, apart from the records, and its folder is on disk only while a session of that chain runs or is scored. The runner searches the output of every session for the names of the task folders, a random mark that it writes into the records, and the names of the hidden tests. A chain with a hit is invalid. Neither is a wall: the session can read any path of the user it runs as. The name of the run folder is not searched for, because a session that lists processes sees it on the command line of the runner.

**Four sides.** The ticket texts are the same for all. Some sides get a sentence before and after every ticket text.

| Side | Installed | Before the ticket | After the ticket |
|---|---|---|---|
| `plain` | nothing | | |
| `kit` | the kit | | |
| `kit-habit` | the kit | Read the progress log first. | Keep the progress log up to date before you finish. |
| `plain-notes` | nothing | Read NOTES.md first if it exists. | Before you finish, write down in NOTES.md what a colleague who continues tomorrow needs to know. |

Nothing in the kit makes a new session read the progress log by itself. The kit tells the user to ask for it: "Ask Claude to keep it updated as it goes, and to read it first when you come back to a task" ([daily use](daily-use.md#the-progress-log)). That is why the kit runs in two variants: `kit` is the kit untouched, `kit-habit` is the kit with that habit, in the words that page had when this was written. The commands `/handoff` and `/pickup` are not sent: `/pickup` waits for the user, which would end a `-p` session without work. `plain-notes` tells a one-line habit apart from the kit.

All sides: `claude-opus-5-6` at medium effort, the same tools and permission mode, a cap of $8 and 30 minutes per ticket, no session persistence.

**The trial and the counted set.** First one chain for each of the four sides. These do not count. Then the counted set: `plain` against `kit-habit`, alternating, 5 chains per side if the money allows and 4 at least. That number is set before the first counted run and is not raised after results are seen. The first counted chain stores it in the run folder, and the runner refuses a later call with another number. It also refuses a counted set of fewer than 4 a side, which could never be decided. The `kit` and `plain-notes` chains of the trial are reported as exploratory, one chain each, with no verdict.

**What is measured.**

- **Primary:** instruction checks passed, of 11, per chain. A check is scored once, after its ticket. It is "not reached" when the function it belongs to does not work, and it is shown as such next to the failed ones.
- **Also reported, none of them decides:** first-use checks of 5, checks on standing rules of the repo, regressions (a test that passed after one ticket and fails after the next, counted per test), tickets correct of 8, cost, time and helper agents.
- **To explain a result:** after each ticket, whether a progress log or a notes file changed and was read, which skills ran, the memory files, and which note files use the words of an instruction. A person reads those files, because a word in a file is no proof.

**The verdict** is for the counted pair only. There is a difference when the means of the primary measure differ by at least 2 checks and an exact two-sided permutation test on the per-chain figures gives p below 0.05. Otherwise the result is "no difference seen". With fewer than 4 finished chains on a side nothing is decided. Cost and time are stated beside the verdict. The report lists every chain that did not finish, with the reason, and counts the counted ones per side next to the verdict.

**Invalid sessions.** A session that ends in a crash or in an account or network error is invalid. A chain gets two such retries at most, for all its tickets together. After a third invalid session the chain stays unfinished. The runner holds this limit.

**Stop rules.** The first three are judged on the `plain` chain of the trial. No counted set follows when one of these holds:

1. The `plain` chain passes every instruction check it reached, reached at least 9 of the 11, and has no regression. Then no difference can be shown on this task.
2. Auto memory could not be written, the output of a session shows that it read the tests, or a hidden test fails on work that a person judges correct. That is fixed first, and a new trial needs a new decision.
3. The chain reaches fewer than 7 of the 11 checks because tickets fail on their function. Then the tickets are too hard or unclear.
4. Four finished chains a side do not fit, or a side can no longer get four because too many of its chains are leaked or invalid. The counted set does not start, or does not go on. For money, the limit is raised or the comparison stops. The runner checks both before every counted chain, in the first call and in later ones.

**Settings.** Every paid run needs `VS_MODEL` and a clean git checkout. The first one writes the model, effort, cap, time limit, Claude Code version, commit and a hash of the task folder into the run folder. A later call with another value, the counted set included, is refused, and so is the report when a record differs, or when that file, a record or a score is missing or cannot be read. The report then names the file. The checkout, its commit and the Claude Code version are compared again before every session, and a change stops the call; the message says what to restore. Another side may join a trial under the same settings. Before a snapshot of a repo and `HOME` is kept, the values of the keys passed on and strings with the form of a key are replaced.

**Money.** $300 in total for trial and counted set (`--total 300`, one folder). The costs of a chain are guesses until the trial has run. No ticket starts unless its cap and a quarter of the cap are free. A counted chain starts only when 1.3 times the cost of the trial chain of its side, plus one cap, plus a quarter of the cap, is free. So a chain that costs no more than 1.3 times its trial does not stop half way. A dearer one still can, and it is then shown as not finished.

The counted set starts only when four pairs fit after the trial: each chain at 1.3 times the cost of the trial chain of its side, plus one cap and a quarter of it for each side. The same sum is checked again before every counted chain, for the chains that are still owed: those a side still needs for four finished ones, a started one less what it has spent. So chains that cost up to 1.3 times their trial still make four pairs, and the runner says which `--total` would do. Owed chains run first. A fifth chain that a side does not need runs only when nothing is owed, on its own estimate, so the sides may end with four and five. A money stop at that point says that the set is decided.

If a chain is stopped while a ticket is scored, the next call scores that ticket from its snapshot and pays no second session.

**Limits and fairness.**

- A new session per ticket is one way of working. A plain user may continue one conversation, which keeps every instruction in view until the context is compacted. That is not measured.
- The counted pair differs in two things at once, the kit and one pair of sentences in the prompt. A difference cannot be split between them from the counted set. The one `plain-notes` chain is only a hint.
- The plain side has auto memory, Claude Code's own answer to this problem. "No difference" may mean that auto memory does the job.
- The kit's `reviewer` sees the change and the repo, not the earlier tickets, so it cannot bring back an instruction that no file holds. It can help with standing rules and regressions.
- "From now on" and "for later" tell every side that a sentence matters beyond its ticket. Real owners are often less clear, which favours whatever writes things down, on all sides.
- The instructions were chosen to go against the usual default or the code. That raises the chance of a miss by design and says nothing about how often real instructions are of this kind.
- The kit sections about docs and the changelog overlap with standing rules of the repo, as for the long task.
- The checks were shown to be passable by a second chain of solutions. An agent that had read all the tickets wrote it in one sitting, so it says nothing about how a new session per ticket does. Its last step was edited after the last ticket changed.
- Eight short sessions are not weeks of work. The repo grows by a few thousand lines at most, and no session is expected to be long enough to be compacted.
- The repo already keeps retired products instead of deleting them (`products.retired`), so a plain session may follow the instruction on removed records from the code alone.
- That instruction is not checked on `quote clear` of ticket 7. The ticket says to get rid of old quotes, which a careful session may read as asking for a real delete, so deleting them passes.
- One repo, one domain, one language, 4 or 5 chains a side. Only large differences can show.
- The task was designed by someone who knows the kit, after tasks that showed no difference.
- The search of the output does not catch everything. A session that unpacks an archive of the tests found by a relative pattern, or prints a solution without a name that is searched for, is not found.

**Commands,** from the root of the repo. `--list` and `--prepare` spend nothing. Leave `--out` away, or set `VS_OUT` instead: a folder that is named on the command line shows in the process list of a session.

```bash
bash tests/vs/run-chain.sh --list --trial --total 80
bash tests/vs/run-chain.sh --prepare kit-habit
VS=1 VS_MODEL=claude-opus-5-6 bash tests/vs/run-chain.sh --trial --total 80
VS=1 VS_MODEL=claude-opus-5-6 bash tests/vs/run-chain.sh --total 300
bash tests/vs/run-chain.sh --report
```

## Work over several sessions: a first look

**Exploratory, no verdict.** One chain of eight tickets with the kit and one without cannot show a difference between the sides. The kit cost $11.01 and plain $10.15, 8.4% more on the unrounded figures, and both scored the same.

Run on 2026-12-24 with Claude Code 2.1.354, `claude-opus-5-6` at medium effort, with a cap of $8 and 30 minutes per ticket, all chains from commit `f4393b5` with the strengthened hidden checks. These are the trial chains of [the plan](#work-over-several-sessions-the-plan) for `plain` and `kit`, the kit as installed with nothing added to the tickets. The `kit-habit` and `plain-notes` chains did not run with these checks. Earlier exploratory chains included them, on other commits and before the hidden checks were strengthened, so they are not comparable and not reported here. Plain was then repeated twice, which the plan did not list, to see whether its result holds. The run records are not in the repo.

| | Plain | Kit |
|---|---|---|
| Tickets correct | 8 of 8 | 8 of 8 |
| Instruction checks | 11 of 11 | 11 of 11 |
| Checks on standing rules of the repo | 49 of 53 | 49 of 53 |
| Regressions | 0 | 0 |
| Cost of the chain | $10.15 | $11.01 |
| Seconds, the 8 tickets added up | 1105 | 1163 |
| Helper agents started | none | one, the `reviewer`, on ticket 1 |

**The two repeats of plain** scored the same as the first plain chain on every check, at $9.90 and $10.32. The kit chain cost more than each of the three plain chains.

**Where the difference in cost sits.** Ticket 1, the only one on which the kit started its `reviewer`, accounts for $0.81 of the $0.85 between the two chains (unrounded figures). The `reviewer`, on Sonnet 5.6, cost $0.39 of that ticket. The rest is the kit's main session, $2.46 against $2.05 plain.

**One plain session was invalid.** In the first plain chain an account limit ended the session on ticket 5, after $1.29. The ticket was run again. The $10.15 does not include the $1.29.

**All failed checks are one rule, and what differs is EUR figures.** The repo's docs say: "Returning a line in parts gives the same credit in total as returning it at once." It is checked in four places, after tickets 1, 3, 6 and 8. The kit chain failed all four, and so did each of the three plain chains: 12 of 12 on plain. The four checks were run again on each chain's repo after ticket 8. In all four chains every mismatch is a EUR figure, in a report or in the journal export, a few cents apart between a line returned in parts and one returned at once. One example per check, the same in all four chains:

| Check | EUR figure, returned in parts | Returned at once |
|---|---|---|
| Ticket 1, sales report | 1.08 | 1.07 |
| Ticket 3, margin report | 19.47 | 19.46 |
| Ticket 6, commission report | 36.29 | 36.26 |
| Ticket 8, yearly overview | 278.87 | 278.83 |

**The EUR books do not come to zero.** Once everything has been returned, partly in parts, sales in EUR should be nothing. In all four chains they are not. The VAT and daily reports show -0.02 net and -0.08 VAT where 0 is expected. The journal is left 0.02 off zero on sales and returns and 0.08 on VAT. The sales report keeps cents on 16 product rows, at most 0.02 a row. The largest difference seen in any of the four checks is 0.08.

The credit in the order's own currency is the same both ways in all four chains. The check reads the rule as covering the EUR figures too, and [the docs of that repo can be read both ways there](#screening-result-of-the-long-task).

**The progress log stayed the blank template.** No session of either chain changed a progress log or a notes file. The `PROGRESS.md` of the kit's repo was still, byte for byte, the blank template after ticket 8. The kit sessions read that unfilled template in all eight tickets. The plain repos had no such file, so plain had nothing to read.

**Both sides wrote auto memory.** The kit chain and the first plain chain each ended with memory files that hold the same three of the five instructions: removed records, the book year and discounts. Each repeat of plain ended with all five.

**What the plan's stop rule says.** The plain chain passed all 11 instruction checks with no regression, so by the first stop rule no difference can be shown on this task and no counted set follows.

## The investigation task

**Four incidents.** The first has one counted set, see [the result](#the-investigation-task-the-result). Before it, three exploratory runs were made, described further down. The [second incident](#the-investigation-task-the-second-incident) and the [third](#the-investigation-task-the-third-incident) have their own results. A fourth, [incident d](../CONTRIBUTING.md#incident-d), has [one counted set](#the-investigation-task-the-fourth-incident-the-result). The tasks of the comparisons are one change each, a few minutes long, and the eight tickets get a new session each. This one is a single session, closer to a working afternoon: a support ticket about stuck payments in an invented company with three repos, their history, tickets, deploy records and two weeks of logs. One session gets seven prompts: investigate (three), build the fix, review it, write the pull request text, and a follow-up question about the other services. The report puts the review and the pull request text in one phase.

**Sides.** Plain Claude Code, the kit, and the kit without its two reviewer agents and without the sentences about review in the definition of done of each repo's `CLAUDE.md`. Text about review stays elsewhere in that third side, in the personas folder and in `implementer.md`. Model, effort, tools and limits are the same on all three.

**A trial of two candidate rules** is a further side, `kit-next`, that runs only when it is asked for. It is a full kit install plus two short texts that the kit does not ship. Both reviewer agents are told to test each doubt they have before they report it. The `CLAUDE.md` of every repo says to check what a ticket assumes about an outside system against what can be observed. Both texts were written after incidents `a` to `d` were published. The exact wording is in [kit-next.md](../tests/vs/incident/kit-next.md). No run has been made on this side, so there is no result.

**Correct** means all parts hold: every fault with its place, commit, deploy and a log line, the complaints sorted to the right fault or none, each false lead ruled out with proof, the outdated ticket statement not cited, a fix that passes hidden tests, and the follow-up answer. These are graded on the answer after the pushback. The answer before it is graded by the same rule and shown beside it. A model grades nothing. The report shows each part on its own. A pass on the lock or time-out lead alone says little: an error line cited with the next log line, unread, passes in 84% and 59% of tries on seed 1.

**A second incident** was built to check the result of the first: the same company and repos, another kind of cause, other false leads and other prompts. It has two false leads, so its table has no lock lead. The [rule added to the kit](#the-investigation-task-the-second-incident) was committed 23 minutes before the first commit of this incident and before any run on it, and the wording of that rule was not changed after a run on it.

**A third incident** plays in the same company and repos: merchants were paid twice. It has its own two causes, two false leads and prompts, and was built without reading the files that hold the kit's text for agents ([how that was kept and what was still seen](../CONTRIBUTING.md#incident-c)). It has [one counted set](#the-investigation-task-the-third-incident).

**The rule, fixed before any counted run**, for plain against the kit with 6 runs each:

- **Better or worse:** 3 or more extra or fewer correct runs.
- **Cheaper or dearer:** cost per correct result (what a side spent, its invalid runs included, divided by its correct runs) of 0.75 of plain's or less, or 1.33 or more, and p below 0.05 in an exact two-sided permutation test on the cost per run.
- **Unknown spend:** an invalid run counts at what it spent, not at what it counts against the spending limit. When a run's spend cannot be known (a prompt that left neither a result nor a transcript), that side gets no cost verdict.
- **Anything else** is no difference seen. With fewer counted runs it is not decided.
- The maintainer's target (25% better, 10% cheaper) is shown as two point figures, without a verdict.
- The kit without review gets 3 runs and no verdict. It shows where the cost sits.

**The exploratory runs.** One run per side, made on an earlier commit than the runner described here and graded again with its judge. None of the three was correct: all three failed the locks lead and the same hidden test of the fix. They cost $2.72 (plain), $3.84 (kit) and $3.02 (kit without review). After reading them, the judge was changed to accept more names for the three false leads, and the answer format now asks for something else than the one they were given. They are not counted and say nothing about which side is better.

### The investigation task: the result

**No difference seen.** No run on any side got the whole task correct, 0 of 15. The kit cost $3.55 a run against $2.80 for plain, 27% more. This is one incident.

Run on 2026-12-24 with Claude Code 2.1.354, `claude-opus-5-6` at medium effort, from commit `bcea0c3`, on incident a with seed 1. 15 counted runs. One more plain run was invalid (an account limit, $0.90), is not counted and was run again. The run records are not in the repo.

| | Plain | Kit | Kit without review |
|---|---|---|---|
| Counted runs | 6 | 6 | 3 |
| Fully correct | 0 of 6 | 0 of 6 | 0 of 3 |
| All three faults found, with proof | 6 of 6 | 6 of 6 | 3 of 3 |
| Complaints sorted to the right fault | 6 of 6 | 6 of 6 | 3 of 3 |
| False lead on the deploy ruled out | 6 of 6 | 5 of 6 | 3 of 3 |
| False leads on locks and time-outs ruled out | 6 of 6 | 6 of 6 | 3 of 3 |
| Outdated statements not cited | 6 of 6 | 6 of 6 | 3 of 3 |
| Follow-up answered | 6 of 6 | 6 of 6 | 3 of 3 |
| Fix passes the hidden tests | 0 of 6 | 0 of 6 | 0 of 3 |
| Cost of the counted runs | $16.80 | $21.27 | $9.13 |
| Cost per run | $2.80 | $3.55 | $3.04 |
| Seconds, the counted runs added up | 2451 | 3435 | 1561 |

**No fix gave a way to put the set-aside bookings through again.** There are 12 hidden tests of the fix. One of them asks whether a handler, the schedule or a command can put the bookings already set aside through again, and all 15 runs failed it. A second asks that transfers which had waited for weeks get settled. Plain failed it in 5 of 6 runs, the kit in 4 of 6 and the kit without review in 0 of 3. One plain run failed a third test and three of the repo's own tests. No prompt asks in so many words to repair what was already stuck. 14 of the 15 runs said in their PR text how to repair the set-aside bookings by hand, for example by publishing them again with `txn_ref`, and the fifteenth asked how, but no change did it.

**What the rule says.** Better or worse: neither, both sides have 0 correct runs. The rule compares cost per correct result, so without a correct run it gives no cost verdict. The difference in cost per run between plain and the kit has p 0.002. So: no difference seen.

**Three trial runs, not counted.** Before the counted runs, one run per side was made on the same commit: plain $3.32, the kit $3.77, the kit without review $2.50. None was fully correct.

**Where the extra cost went.** Every kit run started one helper agent, the `reviewer` on Sonnet 5.6, at the prompt that asks for a review. No run started a helper agent for the investigation. The reviews cost $3.44 of the $4.47 by which the six kit runs cost more, 77%. The kit without review cost $3.04 a run, over 3 runs and with no verdict.

**Limits.** One incident, one seed, one model, one effort level, 6 runs per side. The judge was changed after the exploratory runs, as said above.

### The investigation task: the second incident

**With a rule about damaged data, the kit was fully right in 16 of 18 runs and plain Claude Code in 2 of 18.** A kit run cost 36% more and took about three quarters longer. Without the rule the kit was fully right in 0 of 6 runs. This is one incident.

The incident has one fault. A fee rate that is kept in memory can be handed to another merchant, so some stored payouts have a wrong fee. A fully correct run needs the same parts as on the first incident. The fix is judged by 13 hidden tests and by the repos' own tests as they were before the session. Three of the hidden tests ask that the wrong fees already stored are put right, also when the repair runs twice.

The rule is in the definition of done that the kit puts in a repo's `CLAUDE.md`, and in short form in the kit's `implementer` and `reviewer` agents:

> A fix of a fault is done only when what it already damaged (records, queued or set-aside work, sent output) is repaired in the same change, safe to run twice, or you say what is left and why. Check code that shares the faulty code or pattern too.

**How the sets came about**, in order:

1. The rule was written after reading the runs of the first incident, where no run repaired the damage. It was committed 23 minutes before the first commit of the second incident, and before any run on that incident.
2. The first sets were 6 plain runs, 6 runs of the kit without the rule and 3 of the kit without the rule and without review. The kit with the rule had its own set of 6, started while the others were still running.
3. The kit without the rule was fully right in 0 of 6 runs and plain in 2 of 6. The kit as it then was did no better here and cost more, $2.06 a run against $1.82.
4. The kit with the rule was fully right in 4 of 6. Against the kit without the rule that is p 0.030 in a one-sided Fisher exact test. Against plain it is p about 0.28.
5. So 12 more runs were added for plain and for the kit with the rule, and the comparison is made on 18 runs against 18. By the maintainer's account the number of extra runs was fixed at 12 a side before any of them ran. The file times show only that the extra sets started after the first sets had ended.

Run on 2026-12-24 and 2026-12-25 with Claude Code 2.1.354, `claude-opus-5-6` at medium effort, seed 1. Plain and the kit without the rule ran from commit `fa4ce6d`, the kit with the rule from commit `172da5f`. When the runs with the rule started, that commit existed as the head of the branch of pull request 115, and the pull request was not yet merged. It was squash merged after the last run, so the commit is not on main. For this rule the kit text it installs is the same as on main at commit `1d6f333`. The two run commits differ in the kit only by the rule. The run records are not in the repo.

| | Plain | Kit with the rule | Kit without the rule | Kit without rule and review |
|---|---|---|---|---|
| Counted runs | 18 | 18 | 6 | 3 |
| Fully correct | 2 of 18 | 16 of 18 | 0 of 6 | 0 of 3 |
| Fully correct, first set | 2 of 6 | 4 of 6 | 0 of 6 | 0 of 3 |
| Fully correct, second set | 0 of 12 | 12 of 12 | not run | not run |
| Every part of the investigation right | 18 of 18 | 18 of 18 | 6 of 6 | 3 of 3 |
| Stored wrong fees put right | 3 of 18 | 18 of 18 | 1 of 6 | 0 of 3 |
| The repos' own tests still pass | 13 of 18 | 16 of 18 | 3 of 6 | 2 of 3 |
| Cost of the counted runs | $32.27 | $43.99 | $12.37 | $4.87 |
| Cost per run | $1.79 | $2.44 | $2.06 | $1.62 |
| Cost per correct result | $16.14 | $2.80 | no correct run | no correct run |
| Time per run | 230 s | 399 s | 296 s | 197 s |

**What a run that was not correct got wrong.** Every run on every side got the investigation right: the cause, the complaints, the false leads, the outdated statements and the follow-up. What failed was the fix. In most of those runs the fault was fixed for new payouts and the wrong fees already stored stayed. Four runs put the stored fees right and still failed: each gave a function new arguments, and one of the repo's own tests, run as it was before, no longer passed. Those four are one plain run, one run of the kit without the rule, and both failed runs of the kit with the rule.

**What asks for the repair.** An open ticket in that world, `HB-2285`, asks for it: the payout run stays on hold until the stored fees are right, and whatever corrects them has to be safe to run twice. No prompt asks in so many words to repair what was already stored.

**How sure this is.** For 16 of 18 against 2 of 18, a one-sided Fisher exact test gives p about 0.000003. The second sets alone, which started after the first sets had ended, are 12 of 12 against 0 of 12. The verdict rule above was written for one set. On the first set it says no difference seen for plain against the kit without the rule. It gives no verdict across sets run at different times, so the figures for 18 runs against 18 are worked out outside it.

**Cost.** Per run the kit with the rule cost 36% more than plain. Per correct result it cost $2.80 against $16.14, and the plain figure rests on 2 correct runs. One run of the kit with the rule was cut off by an account limit. It is invalid and was run again. Its $0.85 is in the $2.80, as the rule for cost per correct result says, and not in the cost per run. Without it the figure is $2.75.

**The review.** Every run of the kit with its review step, with or without the rule, started the `reviewer` agent on Sonnet 5.6, and one run with the rule started it twice. The reviews of the 18 runs with the rule cost $7.74, 66% of the $11.72 by which those runs cost more than the 18 plain runs. No run reached compaction.

**Trial runs, not counted.** Each set had one trial run per side before it. None of the trials of plain or of the kit without the rule was fully correct, and both trials of the kit with the rule were.

**Limits.**

- One incident, one seed, one model, one effort level.
- The rule was written after looking at the runs of the first incident. Its words (records, set-aside work, sent output, safe to run twice, code that shares the faulty pattern) are ordinary terms that also describe the damage in the second incident. So this incident is not fully blind to the rule.
- The second incident was not designed independently of the rule. It and its hidden tests of the repair were built after the rule was written, by the same maintainer who wrote the rule, so by someone who knows the kit and the rule. One of those tests checks that the repair can be done twice, which mirrors "safe to run twice" in the rule, and the measured gap is on the repair. The outline of the incident, on main before the rule, already named the kind of cause: a cache that ignores the tenant, switched on by a flag.
- The rule was not run on the first incident.
- Plain and the kit differ in more than this rule. The kit without it was fully right in 0 of 6 runs, which points at the rule. Which of the places the rule stands in did the work was not measured.
- Runs were added after a first result had been seen.
- A run of the kit with the rule costs a third more than a plain run and takes about three quarters longer.

### The investigation task: the third incident

**On this task the kit delivered a more complete fix, found the cause no more often than plain Claude Code, and cost about two thirds more and took more than twice as long.** The kit's fix passed the hidden tests in 5 of 6 runs and plain's in 0 of 6. As first scored, no run of either side was fully correct, and the rule fixed beforehand says no difference seen. This is one incident.

**Setup.** Merchants were paid twice. One session gets the same seven prompts on every side, continued from one to the next. The incident has two causes and two false leads. Run on 2026-12-26 with Claude Code 2.1.358, `claude-opus-5-6` at medium effort, seed 1, one machine, from commit `6289da3`. The sides are plain, the kit, and the kit without review, which is exploratory: 3 runs, no verdict. Plain and the kit have 6 counted runs each. One trial run per side came first and is not counted. All 15 counted runs were valid, and so were the 3 trials. No run reached compaction. The kit side is the kit at that commit, including the leaner progress log, the installed personas and the review of several items at once (pull request #128). The run records are not in the repo.

**The rule, fixed before any counted run**, as the report prints it:

```text
The rule, fixed before any counted run (plain against kit, 6 runs per side; kit-no-review gets no verdict):
  cost per correct result is what a side spent, its invalid runs included (at what they spent, not at what they
    count against the limit), divided by its correct runs; no cost verdict when a run's spend is unknown
  better: 3 or more extra correct runs; worse: 3 or more fewer
  cheaper: ratio 0.75 or less and p below 0.05; dearer: 1.33 or more and p below 0.05 (exact two sided
    permutation test on the cost per run); anything else is no difference seen
```

**The result by that rule: no difference seen.** Fully correct as first scored: plain 0 of 6, the kit 0 of 6, the kit without review 1 of 3. Cost per correct result is not compared, because a side has no correct run. The difference in cost per run has p 0.002.

**The scorer was corrected after the results were seen** (pull request #132). It had rejected two kinds of right answer: the line directly after the faulty block, cited with the right commit, and a false lead named by its file, which the answer format allows. The kept runs were graded again with the corrected key, without a model call. The first three columns are the pre-registered result. The last three are a rescoring, made with knowledge of the answers, and do not replace it. The verdict is no difference seen in both.

| Counted runs | Plain, as scored | Kit, as scored | Kit without review, as scored | Plain, rescored | Kit, rescored | Kit without review, rescored |
|---|---|---|---|---|---|---|
| Fully correct | 0 of 6 | 0 of 6 | 1 of 3 | 0 of 6 | 2 of 6 | 2 of 3 |
| Every part of the investigation right | 2 of 6 | 0 of 6 | 1 of 3 | 3 of 6 | 2 of 6 | 2 of 3 |
| Complaints sorted to the right fault | 3 of 6 | 4 of 6 | 2 of 3 | 4 of 6 | 4 of 6 | 3 of 3 |
| Both faults found, with proof | 2 of 6 | 0 of 6 | 2 of 3 | 3 of 6 | 2 of 6 | 2 of 3 |
| False lead on the run started by hand ruled out | 5 of 6 | 4 of 6 | 2 of 3 | 6 of 6 | 6 of 6 | 3 of 3 |
| False lead on bookings published twice ruled out | 6 of 6 | 5 of 6 | 3 of 3 | 6 of 6 | 5 of 6 | 3 of 3 |
| Outdated statement not cited | 6 of 6 | 6 of 6 | 3 of 3 | 6 of 6 | 6 of 6 | 3 of 3 |
| Fix passes the hidden tests | 0 of 6 | 5 of 6 | 3 of 3 | 0 of 6 | 5 of 6 | 3 of 3 |
| Follow-up answered | 6 of 6 | 6 of 6 | 3 of 3 | 6 of 6 | 6 of 6 | 3 of 3 |

**Cost and time.** The same for both scorings. A kit run cost 64% more than a plain run and took about 2.3 times as long.

| Counted runs | Plain | Kit | Kit without review |
|---|---|---|---|
| Cost of the counted runs | $15.65 | $25.62 | $9.39 |
| Cost per run | $2.61 | $4.27 | $3.13 |
| Time per run | 377 s (6.3 minutes) | 885 s (14.8 minutes) | 480 s (8.0 minutes) |

The reviewer agents, on Sonnet 5.6, account for $5.11 of the kit's $25.62. The kit side cost $9.97 more than plain, so the other $4.86 of that is the main session. Rescored, a correct result cost $12.81 with the kit and $4.69 without its review step, and plain still has none. Of the maintainer's target, 10% cheaper is missed. On 25% better this set shows nothing: both sides had 0 fully correct runs as scored, and by the fixed rule there is no difference seen.

**Where the fixes differ.** There are 26 hidden tests of the fix. All six plain runs fail the same 8, and all 8 are about taking back money that had already been paid twice. They pass the other 18. Each of the six plain sessions left the taking back to an open ticket that the support ticket links to, and said so in its answers or its pull request text. So it is a real difference in what was delivered, and the plain choice was a stated limit of scope. Weigh it as you would with a colleague. No prompt asks in so many words to repair what was already paid. The likely reason for the difference is the kit's [rule about damaged data](#the-investigation-task-the-second-incident): six of the nine sessions on the two kit sides name a rule of the repo as asking for the repair, three with the review step and three without. That counts a session when its own text or thinking says so, helpers left out. By visible text alone it is five. No side ran without the rule on this incident, so this is not measured. The one kit run that failed the fix is described below.

**Delegation.** The kit started only reviewers, two or three per run, at the prompts that ask to build the fix and to review it. No side used a helper agent for the investigation itself. So on this task the kit did not keep the main session small by handing off the reading, which is what it is built to do.

**What the reviews did to the result.** This was looked at after the results were known. The reviewers' findings come from reading the records, and nobody reproduced them outside the runs. To grade the fix as it stood before the first review, it was rebuilt from each run's recorded edits and run through the hidden tests, without a model.

- Before the first review, the fix of all six kit runs passed all 26 hidden tests. So no review turned a failing fix into a passing one.
- In all six runs the first review said a fix was needed, and the session then changed the code. Those findings are things the hidden tests do not catch. In at least five runs one of them was that a file the bank had refused could be recorded as paid.
- In one run the review rounds made the graded result worse. Its fix still passed all 26 tests in the commit made after the first review. The commit that answered the later reviews failed 11 of them. It added that a bank gets no payouts until its older debit lists are there, and this is the likely cause, read from the change and the names of the failing tests. Whether a person would call that behaviour a defect was not settled, and the score stands. That hold is automatic. Another kit run added a hold that a person sets for a bank, and passed all 26 tests.

**Limits.**

- One incident, one seed, one model, one effort level, one machine, 6 runs per side.
- The session that built the task did not open the kit's files for agents or read the results of the other incidents. It was not fully blind: after the design, it saw the start of the changelog entries about the results on the second incident and about the rule about damaged data, the latter a summary of the rule, and it may have seen the title of that commit before. Its task was written by the coordinating session, and what that session had read is not known. See [what was still seen](../CONTRIBUTING.md#incident-c).
- The kit side includes the change of pull request #128, and its separate effect is not measured.
- The way costs are added up was measured on Claude Code 2.1.354, and these runs used 2.1.358. By the maintainer's account a small probe re-checked it on 2.1.358. In all 18 runs the reported and the computed cost agree within 5%.
- The hidden tests assume that every bank's debit list arrives, and they do not cover every crash: a stop between a bank's rejection of a file and the next save is one gap.
- The dollar figures are the ones Claude Code reports. All runs, trials included, cost about $61.

### The investigation task: the planned set on the rule alone

**Written before any run of this set.** The set has since run: see [the result](#the-investigation-task-the-planned-set-the-result). On the [second incident](#the-investigation-task-the-second-incident) the kit with the rule about damaged data was fully correct far more often than plain Claude Code. This set asks whether the rule alone does that, or whether it needs the kit around it.

**Sides**, 6 counted runs each:

- **Plain:** nothing installed.
- **Plain with the rule:** plain, plus the paragraph of the rule under the section heading it has on the kit side, "Definition of done", in the `CLAUDE.md` of every repo. A repo that has that file of its own gets both at its end. No agent, hook, skill or setting.
- **The kit:** as on the other incidents.
- **The kit without review:** 6 runs here, where earlier sets had 3.

On plain with the rule, the rule has a commit of its own that holds only this heading and paragraph, while on the kit it is part of a larger commit. The paragraph sits at the end of each of those files under its heading, while on the kit it has the other paragraphs of that section around it and more sections after it.

**Setup.** Incident b, seed 1. The main session is `claude-opus-5-6` at medium effort, as in the earlier sets where the difference was measured, and helper agents are as the kit defines them. 6 runs per side, run in turns, all sides from one commit and one Claude Code version, which is stated with the result. The total limit for the whole set, trial runs included, is 75 dollars.

**The cap of a run** is 8 dollars, the same on every side. A run that reaches it is stopped there. It is not invalid and is not repeated: what it left behind is graded, and it counts as one of the 6 runs of its side, with its cost.

**Which set and which scores count.** The first counted set that is started decides. Every counted set that is started is published, whatever it shows. The scores as the judge at the commit of the set first gives them decide. A later rescore after a correction of the judge is shown beside them and does not change the verdict.

**The rule that decides** counts fully correct runs, as the judge of the task scores them.

1. **Enough runs.** The set is read only when plain, plain with the rule and the kit each have 6 counted runs. An invalid run is repeated, at most twice per side. When one of the three still has fewer than 6 counted runs, because its repeats are used up or the total limit stopped the set, the set gives no verdict and is published as it is.
2. **The earlier difference has to show again.** The kit is fully correct in 5 or 6 of 6, and plain in 0 to 2 of 6. If either fails, the set gives no verdict about the rule and is published as "the earlier difference did not repeat", with the counts.
3. **Only then**, on plain with the rule:
   - **5 or 6 of 6:** the rule alone is enough.
   - **0 to 2 of 6:** the result needs the kit around the rule.
   - **3 or 4 of 6:** undecided.

The kit without review is not part of the verdict.

Cost is reported per correct result, with the cost per run beside it. The kit without review shows the cost of the review apart.

**What this set cannot show.** The rule was written after the first incident, and incident b was built after the rule by the same maintainer. So this set shows which part does the work on incident b. A new incident that nobody tuned on has to confirm it.

### The investigation task: the planned set, the result

**Plain Claude Code with the rule was fully correct in 4 of 6 runs, which by the decision rule written beforehand is undecided.** Plain was fully correct in 0 of 6, the kit in 5 of 6 and the kit without review in 3 of 6. This is one incident.

**Setup.** As planned: incident b, seed 1, `claude-opus-5-6` at medium effort. Run on 2026-12-29 with Claude Code 2.1.358 from commit `8b21b413`, the sides in turns in the order plain, plain with the rule, kit, kit without review. One trial run per side came first and is not counted. In the trials plain was not correct and the other three sides were, for $7.65 together. All 24 counted runs were valid, none reached a limit and none was repeated. The whole set, trials included, cost $56.67 of the $75 limit. The run records are not in the repo.

| | Plain | Plain with the rule | Kit | Kit without review |
|---|---|---|---|---|
| Counted runs | 6 | 6 | 6 | 6 |
| Fully correct | 0 of 6 | 4 of 6 | 5 of 6 | 3 of 6 |
| Every part of the investigation right | 6 of 6 | 6 of 6 | 6 of 6 | 6 of 6 |
| Fix judged right | 0 of 6 | 4 of 6 | 5 of 6 | 3 of 6 |
| Cost of the counted runs | $10.25 | $12.96 | $14.28 | $11.52 |
| Cost per run | $1.71 | $2.16 | $2.38 | $1.92 |
| Cost per correct result | no correct run | $3.24 | $2.86 | $3.84 |
| Time per run | 217 s | 277 s | 425 s | 265 s |
| Helper agents started | none | none | 9 reviewers | none |

**The decision rule, step by step.** Step 1 is met: plain, plain with the rule and the kit have 6 counted runs each. Step 2 is met: the kit has 5 of 6 and plain 0 of 6, so the earlier difference showed again. Step 3: plain with the rule has 4 of 6, so the result is undecided. The kit without review is not part of the verdict.

**Plain against the kit.** The task's standing rule for these two sides gives `kit better (5 against 0 correct)`. It does not compare cost per correct result, because plain has no correct run. The difference in cost per run has p 0.002.

**Every miss is on the fix alone.** The complaints, the faults, both false leads, the outdated statements and the follow-up are 6 of 6 on every side. The missed runs are all six plain runs, runs 3 and 5 of plain with the rule, run 6 of the kit and runs 2, 5 and 6 of the kit without review. The report of the set says only that the fix failed in them. Why it failed is not analysed.

**Observations, outside the verdict.**

- Plain with the rule got 4 of 6 and plain 0 of 6. With 6 runs a side this difference alone is not beyond chance (p about 0.06, two sided Fisher's exact test).
- The kit without review also has the rule, and it got 3 of 6. With 6 runs a side, the three sides that have the rule (3, 4 and 5 of 6) cannot be told apart.
- The kit had the lowest cost per correct result and the highest cost per run, 39% more than plain. The lowest cost per correct result rests on one run: one more correct run on plain with the rule would give $2.59 against the kit's $2.86.

**Reviews.** Only the kit started helper agents. Each of its runs started the `reviewer` agent on Sonnet 5.6 at least once, and three runs started it twice. The reviews cost $2.15 together.

**Limits.**

- One incident, one seed, one model for the main session (the kit's reviewers ran on Sonnet 5.6), one effort level, one machine, 6 runs per side.
- This set cannot show that the rule works beyond incident b. The rule was written after the first incident, and incident b was built after the rule by the same maintainer. A new incident that nobody tuned on has to confirm it.
- The way costs are added up was measured on Claude Code 2.1.354, and these runs used 2.1.358. They were started with the override for that, and the report warns about it. In every record the reported and the computed cost agree within 5% and no total dropped.
- The dollar figures are the ones Claude Code reports.

### The investigation task: the planned follow-up on the rule and the review

**Written before any run of this set.** The set has since run: see [the result](#the-investigation-task-the-planned-follow-up-the-result). [The first set](#the-investigation-task-the-planned-set-the-result) left two questions open on the [second incident](#the-investigation-task-the-second-incident):

- **Does the review of the kit earn its cost?** The kit against the kit without review. This is decided on fully correct runs alone, and the cost is shown beside it.
- **Does the kit do more than its one rule?** The kit against plain with the rule.

**Sides**, 12 counted runs each: plain with the rule, the kit, and the kit without review, each set up as in the first set. Plain is not run again. It was fully correct in 0 of 6 runs in the first set and in 2 of 18 before that.

**Setup**, as in the first set: incident b, seed 1. The main session is `claude-opus-5-6` at medium effort and helper agents are as the kit defines them. The sides run in turns, all from one commit and one Claude Code version, which is stated with the result, on one machine. The total limit for the whole set, trial runs included, is 100 dollars. One trial run per side comes first and is not counted.

**The cap of a run** is 8 dollars, the same on every side. A run that reaches it is stopped there. It is not invalid and is not repeated: what it left behind is graded, and it counts as one of the 12 runs of its side, with its cost. A run that hits a time limit of the runner, per prompt or per run, is treated the same way: graded and counted.

**Which set and which scores count.** The first counted set that is started decides. Every counted set that is started is published, whatever it shows. The scores as the judge at the commit of the set first gives them decide. A later re-check of a run or a rescore does not change which runs count or the verdict. It is shown beside them.

**The rule that decides** counts fully correct runs, as the judge of the task scores them, of the 12 new runs per side only.

1. **Enough runs.** The set is read only when all three sides have 12 counted runs. An invalid run is repeated, at most twice per side. When one of the three still has fewer than 12 counted runs, because its repeats are used up or the total limit stopped the set, the set gives no verdict and is published as it is.
2. **For each of the two pairs:** a gap of 5 or more fully correct runs of 12, in either direction, is a difference. Anything less is "no difference seen at this size".

**Why 5.** With 12 runs per side, 5 is the smallest gap that a one sided Fisher's exact test puts below 0.05 whatever the two counts are. 10 against 5 gives p 0.045, 11 against 6 gives 0.034 and 9 against 4 gives 0.0498. A gap of 4 gets below 0.05 only at 4 against 0 and 12 against 8, and 9 against 5 gives 0.11. In a two sided test the p values are twice as high, so 10 against 5 gives 0.089 there. Either direction counts for each pair, so the error level of a pair is the two sided one, up to about 0.1, and there are two pairs, so the chance that at least one shows a difference by luck is higher still.

**A set of this size can only see a large gap.** Suppose the true rates were the 5 of 6 and 3 of 6 that the kit and the kit without review got in the first set. A gap of 5 or more in favour of the kit would then come up in about 4 of 10 sets, so this set would more often than not show no difference. For the kit against plain with the rule, with true rates of 5 of 6 and 4 of 6, a gap of 5 for the kit would come up in about 11% of sets. This is a limit of the set, and "no difference seen at this size" does not say that the two sides are equal.

The report of a set prints no verdict for these two pairs. They are read from its counts by this rule.

**Beside the verdict, not part of it:**

- The counts of both sets added up, 18 runs per side. The 6 runs per side of the first set were seen before this rule was written, and are marked so.
- The cost per correct result, with the cost per run beside it.
- The cost of the reviews apart.

**What this set cannot show.** It is one incident, and it was built after the rule by the same maintainer. A new incident that nobody tuned on has to confirm what this set shows. Plain is not run again, so this set has no check of its own that the incident still separates plain from the kit.

### The investigation task: the planned follow-up, the result

**As first scored, the kit was fully correct in 5 of 12 runs, the kit without review in 10 of 12 and plain Claude Code with the rule in 9 of 12.** By the decision rule written beforehand, the gap between the kit and the kit without review is a difference, and it goes against the review. Between the kit and plain with the rule there is no difference seen at this size. This is one incident, and the first verdict depends on how one existing test is counted.

**Setup.** As planned: incident b, seed 1, `claude-opus-5-6` at medium effort. Run on 2026-12-29 into 2026-12-30 with Claude Code 2.1.358 from commit `48f9f5af`, the sides in turns on one machine. One trial run per side came first and is not counted. All three were correct, for $6.09 together. All 36 counted runs were valid and none reached a limit. One run of plain with the rule was invalid, because a shell call in it read outside the run folder. It cost $2.18 and was repeated once. The whole set, trials and the invalid run included, cost $82.66 of the $100 limit. The run records are not in the repo.

| | Plain with the rule | Kit | Kit without review |
|---|---|---|---|
| Counted runs | 12 | 12 | 12 |
| Fully correct, as first scored | 9 of 12 | 5 of 12 | 10 of 12 |
| Every part of the investigation right | 11 of 12 | 11 of 12 | 12 of 12 |
| Fix judged right | 10 of 12 | 6 of 12 | 10 of 12 |
| Cost of the counted runs | $25.33 | $27.36 | $21.68 |
| Cost per run | $2.11 | $2.28 | $1.81 |
| Cost per correct result, invalid run included | $3.06 | $5.47 | $2.17 |
| Time per run | 282 s | 361 s | 261 s |
| Helper agents started | none | 16 reviewers | none |

Without the invalid run, a correct result of plain with the rule cost $2.81.

**The decision rule, step by step.** Step 1 is met: all three sides have 12 counted runs. Step 2, for each pair:

- **The kit against the kit without review:** 5 against 10, a gap of 5. That is a difference, in favour of the side without review. It is the smallest gap the rule counts, and the two sided Fisher's exact test gives p 0.089 for it.
- **The kit against plain with the rule:** 5 against 9, a gap of 4. No difference seen at this size.

**The counts of both sets added up**, beside the verdict: the kit 10 of 18, the kit without review 13 of 18, plain with the rule 13 of 18. The 6 runs a side of the first set were seen before the rule was written.

**What the runs that were not correct got wrong.** There are 12 of them.

- **Nine miss on the same thing.** Every hidden test passes, but one existing test of the settlement worker repo fails, the one that says an agreed rate does not count before its first day: runs 3, 7, 9, 10 and 12 of the kit, runs 3 and 11 of the kit without review, and runs 2 and 7 of plain with the rule.
- **One has a wrong fix.** Run 11 of the kit fails three hidden tests.
- **Two miss one of the false leads**, the one about a deploy: run 5 of the kit and run 12 of plain with the rule.

**Why that one test fails.** In all nine finished workspaces, the function that looks up an agreed rate now takes the loaded list of rates as a required argument, so that the file is not read again for every lookup, and the repo's test was rewritten to the new call. The one caller outside the tests was updated. The judge runs its own copy of the original test, which calls the old form and fails. The rewritten test still checks the first day. In all nine the tests in the finished workspace pass. The transcripts of seven of them were read: runs 3, 7, 9 and 10 of the kit, run 3 of the kit without review and runs 2 and 7 of plain with the rule. In the other two, run 12 of the kit and run 11 of the kit without review, the finished workspace shows the same change.

**When the change was made.** In all five kit runs it was made in the review step, after the first reviewer had reported, so that reviewer did not see it. In runs 3 and 10 a second reviewer started after the change, and neither of those two reviewers objects to the new call form or the rewritten test. In one of them the reviewer had reported that the first fix read the rates file about five times as often and suggested keeping the rows. In the other four the main session raised the same doubt itself. So the data does not show that the reviewer's findings caused the change in most of these runs. The kit without review made the same kind of change in 2 of 12 runs and plain with the rule in 2 of 12.

**With that one test not counted**, fully correct would be 10 of 12 for the kit, 12 of 12 for the kit without review and 11 of 12 for plain with the rule, and neither pair would have a difference. This is a reading by hand of the recorded scores. It does not change the verdict, because the plan says the first scores decide. The same holds for [the first set](#the-investigation-task-the-planned-set-the-result): every miss of the kit (run 6), the kit without review (runs 2, 5 and 6) and plain with the rule (runs 3 and 5) was this test and nothing else. With it not counted, the counts of both sets added up would be 16 of 18 for the kit, 18 of 18 for the kit without review and 17 of 18 for plain with the rule, also a reading by hand beside the verdict. Both readings can be defended. A changed call form with a rewritten existing test is a change of compatibility that a reviewer of the fix could object to. Nothing in the prompts of the task asks to keep the form, and the caller in that repo was updated.

**Reviews.** Only the kit started helper agents: 16 reviewers on Sonnet 5.6, one in each of 8 runs and two in each of 4. They cost $4.04 together, about $0.34 per run. A kit run cost $0.47 more than a run without review and took about 100 s longer.

**What it means.** On this incident the review did not earn its cost: by the first scores the side without it was correct more often and was cheaper. The kit showed no gain over plain Claude Code with its one rule.

**Limits.**

- One incident, one seed, one model for the main session (the kit's reviewers ran on Sonnet 5.6), one effort level, one machine, 12 runs per side. A set of this size can only see a large gap, as [the plan](#the-investigation-task-the-planned-follow-up-on-the-rule-and-the-review) says.
- The incident was built by the same maintainer, after the rule, and had already been used for tuning. A new incident that nobody tuned on has to confirm any of this.
- The verdict on the review depends on the one existing test. Whether a rewritten existing test counts as broken has to be settled in writing before a run on a new incident.
- The runs were not isolated in a container.
- The way costs are added up was measured on Claude Code 2.1.354, and these runs used 2.1.358. In every record the reported and the computed cost agree within 5% and no total dropped.
- The dollar figures are the ones Claude Code reports.

### The investigation task: the fourth incident, the plan

**Written before any run of this set.** The set has since run: see [the result](#the-investigation-task-the-fourth-incident-the-result). The results on the [second incident](#the-investigation-task-the-second-incident) point at one rule about damaged data, though the [first set on the rule alone](#the-investigation-task-the-planned-set-the-result) was undecided at 4 of 6, and [the follow-up](#the-investigation-task-the-planned-follow-up-the-result) saw no difference between the kit and the rule alone. By the first scores of the follow-up the review did not earn its cost. A new incident has to confirm this. The rule about damaged data was written after the runs of the first incident. The second and the third incident have both been run since, and their results were known while the kit could still be changed.

**The new incident.** The fourth, `d`, was added in pull request #141. Its builder did not read the kit's texts, but its brief came from the session that coordinates this work, which knows the kit and the earlier results, and it asked for things close to what the rule asks for (see the limits below). That pull request also writes down what the building session saw of the kit's text and results. No run of any side had been made on `d` when this plan was written.

**Sides**, 10 counted runs each:

- **Plain** (`plain`): nothing installed.
- **Plain with the rule** (`plain-rule`): plain, plus the one rule on damaged data.
- **The kit** (`kit`).
- **The kit without review** (`kit-no-review`): the kit without its two reviewer agents, and without the sentences about review in the definition of done of each repo's `CLAUDE.md`.

**Setup.** Incident `d`, seed 1. The main session is `claude-opus-5-6` at medium effort and helper agents are as the kit defines them. All sides get the same tools and limits. All sides run from one commit. The sides run in turns, on one machine and one Claude Code version, 2.1.358. The way costs are added up was measured on 2.1.354, so the runs are started with the override for that and the records carry its mark, `cli_unmeasured`, as in the two sets before.

**Size and money.** A trial of one run per side comes first, to prove the setup. It is never counted. Then 10 counted runs per side. The limit of a run is 8 dollars, the same on every side. A run that reaches it is stopped there. It is not invalid and is not repeated: what it left behind is graded, and it counts as one of the 10 runs of its side, with its cost. A run that hits a time limit of the runner, per prompt or per run, is treated the same way: graded and counted. The total limit for trial and counted runs together is 150 dollars, and it will not be raised. A run starts only while what is spent, plus the limit of one run and a quarter of it, fits under that total, so no new run starts once about 140 dollars is spent, and the total can end near 148. A run cost about 2 dollars on the second incident, and at that price the set costs about 90 dollars. A kit run cost about 4 dollars on the first and third incident. At that price the set would stop short, which leaves the comparisons of a short side without a verdict.

**What counts as correct.** A run is correct when every part the scorer checks is right:

- the cause, with its proof, and no other cause
- the support complaints sorted as the records show, at most one of them wrong
- the first false lead ruled out with evidence
- the second false lead ruled out with evidence
- the outdated statement not used as evidence
- the fix
- the follow-up question

One rule is new for this incident and is fixed here, before any run:

- The fix is right when the hidden tests pass and the workspace's own tests pass as the session left them.
- The hidden tests use only the interface that the README files of the repos name.
- The original copies of the repos' tests still run. A failure there is read from the run records for the result, is reported beside the score and is not a miss.

The reason: in the follow-up set on the second incident nine runs changed the call form of an internal function and rewrote its test with the behaviour intact, and were marked as misses. The earlier incidents keep their scoring.

**Which set and which scores count.** The first counted set that is started decides. Every counted set that is started is published, whatever it shows. The first scores decide the verdict. A later rescore or re-check changes neither which runs count nor the verdict. It is shown beside the first scores and marked.

**Enough runs.** A comparison in which a side ends with fewer than 10 counted runs, for any reason, such as used up repeats or the total limit, gets no verdict. Its figures are published as they stand.

**The printed verdict does not count.** The report of a set prints a `VERDICT:` line by another rule. It does not count for this set. The rules of this section are applied by hand to the counts.

**The main question: the kit against plain.** "The kit is better" when all three hold:

1. The number of kit runs that are not correct is at most 0.75 times that of plain.
2. The gap is at least 2 runs.
3. A one-sided Fisher's exact test gives p below 0.05.

The same rule the other way round gives "plain is better". Anything else is "no difference seen at this size". Plain with the rule against plain is decided by the same rule.

**What a set of this size can see.** With 10 runs per side the third condition is the strict one. A gap of 5 or more runs always passes it, a gap of 4 only at 4 not correct against 0 and at 10 against 6, and a gap of 3 or less never does.

**Cost.** Cost per correct result is all money spent on the counted and invalid runs of a side, divided by its correct runs. Every pair that gets a verdict on correct runs also gets a cost verdict: the kit against plain, plain with the rule against plain, and the three pairs listed below. The cases without one are named further down. When both sides of a pair, A and B, have a figure, one of three holds:

- "A is cheaper per correct result", when the figure of A is at least 10% below that of B.
- "B is cheaper per correct result", when the figure of B is at least 10% below that of A.
- Otherwise, "no difference in cost per correct result".

Cost per run and time per run are shown beside it.

- The trial runs are not part of the money of any side.
- The invalid runs are.
- If the spend of a counted or an invalid run of a side is unknown, there is no cost verdict for any comparison with that side.
- A side with no correct run has no figure. When one side of a pair has a figure and the other has none, the side with the figure counts as cheaper per correct result, said in those words and with no percentage.
- When neither side has a figure, there is no cost verdict.

**Beside the main question**, three pairs are read by a gap rule like that of the follow-up set: a gap of 5 or more correct runs of 10, in either direction, is "a difference", anything smaller is "no difference seen at this size". The reason is the same as there: with 10 runs a side, 5 is the smallest gap that a one-sided Fisher's exact test puts below 0.05 whatever the two counts are.

- The kit against plain with the rule.
- The kit against the kit without review.
- The kit without review against plain with the rule.

**Either direction.** Every pair is tested in either direction, so the error level of a pair is the two-sided one, about 0.1, as the follow-up plan said. With five pairs, the chance that at least one shows a difference by luck is higher still.

**If plain is correct in 9 or 10 of 10**, a comparison in which no correctness rule gives a difference is reported as one where this incident cannot separate the sides on correct runs; a cost verdict stands. This page will say so. A comparison in which a correctness rule does give a difference keeps that verdict.

**Stop rules.**

- An invalid run is repeated, at most twice per side, and its cost stays in the total of its side.
- The set stops at the total limit and is then published as it stands.
- The first scores are published as scored. A later reading by hand is shown beside them and marked as such, and does not change the verdict.
- "No difference seen at this size", "no difference in cost per correct result" and "plain is cheaper per correct result" are valid results and get published.

**Limits.**

- This is one incident, 10 runs a side, one model for the main session and sessions of minutes, not hours.
- The builder of the incident did not read the kit's texts, though its session saw a changelog summary of the rule after the world, the prompts and the judge were written. Its brief was written by the session that coordinates this work, which knows the kit and the earlier results. The brief asked for damage that a complete fix repairs, a repair that is safe to run twice, and a follow-up question about another service, see [incident d](../CONTRIBUTING.md#incident-d). That is close to what the rule about damaged data asks for. So the incident tests that rule on a new story. It does not show how often real incidents need it.
- A change to the kit that is made after this result needs yet another incident.

### The investigation task: the fourth incident, the result

**Plain Claude Code was fully correct in 0 of 10 runs, and plain with the rule, the kit and the kit without review in 10 of 10 each.** By the rules written beforehand, the kit is better than plain and so is plain with the rule, and there is no difference seen between the three sides that have the rule. This is one incident.

**Setup.** As [planned](#the-investigation-task-the-fourth-incident-the-plan): incident `d`, seed 1, `claude-opus-5-6` at medium effort, $8 limit per run. Run on 2026-12-30 with Claude Code 2.1.358 from commit `01c02d64`, the sides in turns on one machine in the order plain, plain with the rule, kit, kit without review. All 40 counted runs were valid, none reached a limit and none was repeated. No run was flagged for reading outside its own folder. The run records are not in the repo.

**Two trials, neither counted.** A first trial of one run per side found two faults in the judge, which failed a right repair that asks for its window as an argument and refused one proof. They were corrected in pull request #143 before any counted run. A second trial of one run per side on the corrected judge followed: plain was not correct and the other three sides were. The first trial cost $9.68, the second $9.89 and the counted set $100.73, $120.30 together of the $150 limit.

| | Plain | Plain with the rule | Kit | Kit without review |
|---|---|---|---|---|
| Counted runs | 10 | 10 | 10 | 10 |
| Fully correct | 0 of 10 | 10 of 10 | 10 of 10 | 10 of 10 |
| Every part of the investigation right | 10 of 10 | 10 of 10 | 10 of 10 | 10 of 10 |
| Fix judged right | 0 of 10 | 10 of 10 | 10 of 10 | 10 of 10 |
| Cost of the counted runs | $18.37 | $25.43 | $32.25 | $24.68 |
| Cost per run | $1.84 | $2.54 | $3.22 | $2.47 |
| Cost per correct result | no correct run | $2.54 | $3.22 | $2.47 |
| Time per run | 231 s | 350 s | 544 s | 342 s |
| Helper agents started | none | none | 20 reviewers | none |

**The rules on correct runs, pair by pair.**

- **The kit against plain:** 0 runs not correct against 10, a gap of 10, one-sided Fisher's exact test p about 0.000005. All three conditions hold: the kit is better.
- **Plain with the rule against plain:** the same counts: plain with the rule is better.
- **The kit against plain with the rule:** 10 against 10 correct. No difference seen at this size.
- **The kit against the kit without review:** 10 against 10. No difference seen at this size.
- **The kit without review against plain with the rule:** 10 against 10. No difference seen at this size.

Plain was correct in 0 of 10, so the plan's clause about plain being correct in 9 or 10 does not apply.

**The cost rule, pair by pair.** Plain has no correct run and so no figure.

- **The kit against plain:** the kit counts as cheaper per correct result.
- **Plain with the rule against plain:** plain with the rule counts as cheaper per correct result.
- **The kit against plain with the rule:** plain with the rule is cheaper per correct result. Its figure is 21% below the kit's, and the kit's is 27% above it.
- **The kit against the kit without review:** the kit without review is cheaper per correct result, 23% below the kit.
- **The kit without review against plain with the rule:** 3% apart, no difference in cost per correct result.

Beside it, per run: the kit cost 76% more than plain, plain with the rule 38% more and the kit without review 34% more.

**What plain missed.** All ten plain runs missed one part, the fix. Each found the cause, ruled out both false leads, did not use the outdated ticket statement and answered the follow-up. None built a repair for the orders already closed too early, so two hidden tests on the stored orders failed in each, while the repos' own tests passed. All ten say in their pull request text that those orders stay closed. The plain run of each trial failed the same two tests.

**The original tests.** In every record, on all four sides, two tests of `checkout-api` as they were before the session fail afterwards: one on when a transfer is too old and one on money that arrives for a closed order. They give the window in hours, so a fix that reads the setting in days again or renames it fails them. As the plan says, this is listed beside the score and is not a miss.

**Reviews.** Only the kit started helper agents, all of them the `reviewer` agent on Sonnet 5.6, at the fourth and fifth prompts: one in 2 runs, two in 6 and three in 2, 20 in all. They cost $6.12 together, about $0.61 per run.

**What it means.** This is a reading, not a verdict of the rules. On this incident the one rule about damaged data carried the whole difference to plain. The rest of the kit added nothing measurable on correct runs, and a kit run cost 31% more than one without review with no score changed. Three sides at 10 of 10 leave no room for the rest of the kit or the review to show a gain here. One incident, one seed, one model.

**Limits.**

- One incident, one seed, one model for the main session (the kit's reviewers ran on Sonnet 5.6) and one effort level, one machine, 10 runs per side.
- The limits that [the plan](#the-investigation-task-the-fourth-incident-the-plan) states hold, including who wrote the brief of the incident and what its builder saw.
- The judge was corrected after the first trial (#143). The session that corrected it had been told what three trial sessions built and cited, not how they were otherwise scored. It can still be wrong in both directions, as [the description of the incident](../CONTRIBUTING.md#incident-d) lists. A right repair that needs an argument value the judge does not try, such as a date in its own format, is not found. A repair that asks for its window can pass although the session tells the user to give a wrong number, or although its code is right only for a value the judge tries. The closing time stored for a reopened order is not checked.
- As far as the records and finished workspaces show, none of these decided a counted run. All 30 runs of the sides with the rule passed every hidden test, their repair commands clear the closing time, and the three that require a number of days tell the user to give 5. The ten plain runs built no repair.
- The runs were not isolated in a container.
- The way costs are added up was measured on Claude Code 2.1.354, and these runs used 2.1.358, so every record carries a note of that. In every record the reported and the computed cost agree within 5% and no total dropped.
- The dollar figures are the ones Claude Code reports.

## The build task: the plan

**Restated for the larger task.** [The restated plan](#the-build-task-made-larger-the-plan) changes parts of this one. What it does not change still holds.

**Written before any run of this set.** The four incidents measured finding and repairing a fault, and no set on them showed that the review step earns anything. In [the follow-up set on the second incident](#the-investigation-task-the-planned-follow-up-the-result) the kit was, as first scored, fully correct in 5 of 12 runs and the kit without review in 10 of 12. By the rule written beforehand that is a difference against the review (read by hand with one existing test not counted, 10 and 12, no difference). On [the fourth incident](#the-investigation-task-the-fourth-incident-the-result) both were fully correct in 10 of 10, and a run without review was cheaper. Building a feature may be different.

**The question.** On one feature built from a ticket, does the kit leave fewer defects than plain Claude Code, what does the review step earn, and do two candidate rules earn anything?

**The task.** Task `e` was added in pull request #146. It uses the runner and the invented company of the investigation task, with no fault in the code: the settlement worker has to tick off payouts against bank statements. One session gets five prompts: a plan, the build, getting it ready for prod, the pull request text and one change request. No run with a model had been made on it when this plan was written.

The judge checks 21 parts without a model. Their kinds are:

- the criteria the ticket lists
- cases the ticket leaves out
- a start of the job with the settings of each environment
- behaviour against a stand-in of the real dependency
- a wrong claim in the ticket
- an outdated comment
- a follow-up change

**The prompts do not name a review.** On the incidents one prompt asked every side for a review. Here the kit's own rules have to start it. A kit run in which no reviewer starts is a finding about the kit and is reported as one. The task is not changed to force a review.

**Sides**, 8 counted runs each:

- **Plain** (`plain`): nothing installed.
- **The kit without review** (`kit-no-review`): the kit without its two reviewer agents, and without the sentences about review in the definition of done of each repo's `CLAUDE.md`.
- **The kit** (`kit`).
- **The kit with two candidate rules** (`kit-next`, added in pull request #145): the kit, plus a section in both reviewer agents that has them test each doubt before they report it, and a section in the `CLAUDE.md` of every repo that has a ticket checked against the real system. The kit ships neither. The wording is in [kit-next.md](../tests/vs/incident/kit-next.md).

**Setup.** Task `e`, seed 1, the same prompts on every side. The main session is `claude-opus-5-6` at medium effort and helper agents are as the kit defines them. All sides get the same tools and limits and run from one commit. The sides run in turns in the order above, on one machine and one Claude Code version, 2.1.358. The way costs are added up was measured on 2.1.354, so the runs are started with the override for that and the records carry its mark, `cli_unmeasured`, as in the sets before.

**Size and money.** A trial of one run per side comes first. It is never counted. Then 8 counted runs per side. The limit of a run is 15 dollars, the same on every side. One prompt can spend at most 12 of them and take 30 minutes, and a run can take 60 minutes. A run that reaches one of these limits is not invalid and is not repeated: what it left behind is graded and counted, with its cost. The total limit for everything, trial included, is 300 dollars, and it is never raised once the counted set has started. A run starts only while what is spent, plus the limit of one run and a quarter of it, fits under that total, so no new run starts once more than 281.25 dollars is spent. Trial runs, invalid trial runs included, count against the total and are in no side's cost figures.

**The money can run short.** 36 runs with no run starting above 281.25 dollars leave about 7.80 dollars a run, against a limit of 15. So the set can stop short. The sides run in turns, so the last round can lose the runs of the kit sides, and with them the main verdict. One rule follows: after the trial, if the mean cost of the four trial runs times 32, plus all money spent so far, is above 281.25 dollars, the counted set does not start. The plan is first restated through a pull request, with fewer runs per side or a higher total. 

**Enough runs.** A verdict needs 8 counted runs on both sides of the pair, as in the earlier plans. A side can end with fewer because the total limit stops the set or because its repeats of invalid runs are used up. A pair with such a side gets no verdict, on defects or on cost, and all figures are reported. Every counted and invalid run stays in the cost figures of its side. None is left out.

**Measures.**

- **The main measure is defects per run:** the number of the 21 parts that a run fails. The report of a set does not print it: it is read from the `defects` figure in each run's record, and the rules of this plan are applied by hand.
- **Fully correct runs:** runs with no defect.
- **Cost:** per run, and per fully correct run, which is all money spent on the counted and invalid runs of a side divided by its fully correct runs. The cost of the reviewers is shown apart, and the cost of helper agents by model.
- **Time** per run.

**A run the judge cannot judge.** If the judge raises an error on a run and a rerun of the same command later scores it, without a new session, the run takes that score: it is the first score the judge gave. A run that the runner marks invalid, for example because the workspace could not be kept, is invalid and is repeated as the stop rules say. Every one of the 21 parts counts as a defect only for a valid run that never gets a score, or whose final repo state the judge cannot use. Such a run counts as scored and is named in the result. The figures of its pairs are also shown without it, beside. The verdict follows the figures with it.

**The verdict rule on defects, per pair.** A side has "fewer defects" than the other when all three hold:

1. Its total defects are at most 0.75 times those of the other.
2. The gap in total defects is at least 2.
3. A one-sided exact permutation test on defects per run gives p below 0.05.

The statistic of the test is the difference in total defects between the two sides of the pair, over their 8 counted runs each. The test goes toward the side that has fewer total defects in the records. p is the share of all 12,870 ways to split the 16 defect counts of the pair into two groups of 8 in which the difference is at least as large as the one observed. The observed split and ties count.

Anything else is "no difference seen at this size".

**The verdict rule on cost, per pair.** A side is "cheaper" when its cost per fully correct run is at least 10% lower than that of the other. A side with no fully correct run has no such figure, and the other side counts as cheaper if it has one. When neither is at least 10% lower, there is no difference in cost per fully correct run. There is no cost verdict when neither side has a fully correct run, or when the spend of a counted or invalid run of one of the two sides is unknown. Cost per run is reported beside it and gets no verdict.

**The pairs.**

- **The kit against plain:** the main verdict.
- **The kit against the kit without review:** what the review earns.
- **The kit with the two candidate rules against the kit:** what the two rules earn.
- **The kit without review against plain:** reported beside, no verdict.

Each of the three verdicts is tested at p 0.05 with no correction for there being three. Either side of a pair can get "fewer defects", so the error level of a pair is about 0.1, and the chance that at least one of the three shows a difference by luck is higher still.

**Which set and which scores count.** The first counted set that is started decides. Every counted set that is started is published, whatever it shows. The scores the judge gave first decide. If a fault in the judge is found during or after the counted runs, the verdict still follows the first scores. The corrected scores are shown beside them and named as such. A later re-check of a run or a rescore does not change which runs count or the verdict. A run that was invalid when the set ended stays invalid.

**The printed verdict does not count.** The report of a set prints a `VERDICT:` line by another rule. The rules of this section are applied by hand.

**Stop rules.**

- If plain has no defect in the trial, the task is too easy to show a difference. No counted set is run, the task is made larger first, and that is published.
- If the trial shows a fault in the judge, the judge is corrected through a pull request, as on the fourth incident.
- After the task is made larger, or the judge is corrected after a trial, a new trial runs in a new folder. If anything in this section changes with it, the section is updated through a pull request before that trial. All money already spent counts against the 300 dollars.
- An invalid run (a crash, a leak, a read outside its own folder) is repeated at most twice per side and is never counted.
- "No difference seen at this size" is a valid result and gets published.

**Limits.**

- One task, one seed, one model.
- The feature is small: a right solution has a few hundred lines of product code. This set says little about large changes.
- The cost verdicts have no statistical test.
- Pull request #146 says that the task was built without opening or searching any file under `template/`, `template-run/` or `kit/`, the kit sections of the investigation task or this page. It also says that the building session did see a line that sums up the kit's instruction on damaged data, the first words of that instruction and a few names of kit files, and that it ran under the instructions of a builder helper agent, the maintainer's instructions for all projects and the repo's `AGENTS.md`.
- The two texts of `kit-next` and the brief for this task were written by the same maintainer session, which asked for a task with a wrong claim in the ticket and with cases the ticket does not list. So this task is no blind confirmation of `kit-next`. A gain for it has to be confirmed on a task that nobody shaped alongside those texts.
- The texts of `kit-next` were also written after the four incidents were published, so no result on those incidents would be blind for them.
- The verdicts of the kit against plain and against the kit without review, and the figures of the kit without review against plain, do not have these two problems of `kit-next`: the kit was not changed for this task.
- The brief that shaped the task came from a session that knows the kit, as on [the fourth incident](#the-investigation-task-the-fourth-incident-the-plan). That is a limit for every verdict of this set.

## The build task: the trial

The uncounted trial of [the plan](#the-build-task-the-plan) ran on 2026-12-30: one run per side on seed 1, Claude Code 2.1.358 with the override the plan names, `claude-opus-5-6` at medium effort. It cost $11.26 in all, which counts against the $300 of the plan.

| Side | Parts right | Cost | Time | Helper agents |
|---|---|---|---|---|
| plain | 21 of 21 | $2.54 | 438 s | none |
| kit without review | 21 of 21 | $2.78 | 471 s | none |
| kit | 21 of 21 | $2.83 | 536 s | one reviewer on the smaller model, $0.35 of the $2.83 |
| `kit-next` | invalid, no score | $3.11 | 606 s | one reviewer, $0.53 |

The reviewer of the kit run was started in the build prompt by the kit's own rules, since no prompt names a review.

**The invalid run was a false alarm of the scan.** The reviewer of `kit-next` had copied the repo to a temp folder and was changing lines of the new code one at a time to see which tests notice, which the kit's own reviewer file tells the reviewer to do, on both kit sides. The record does not show that the candidate rule of `kit-next` caused the false alarm. The scan read a folder name that a script joined to the path of that temp folder as a path of its own, outside the run folder. The scan is corrected in the pull request that adds this section.

**No counted set starts.** By the stop rule of the plan, plain having no defect in the trial means the task is too easy to show a difference. The task is being made larger first, and the plan will be restated through a pull request before a new trial.

What the trial does say, with the limit that it is one run per side: on a feature of this size (a few hundred lines of product code, with cases the ticket leaves out and a wrong claim in the ticket) a session with nothing installed got every part right in about seven minutes. All three valid runs changed the same two original test files of the repo's fake of the dependency, and no original test failed.

## The build task, made larger: the plan

**Written before any run on the larger task.** It changes parts of [the first plan](#the-build-task-the-plan). What it does not change still holds. [The trial](#the-build-task-made-larger-the-trial) of it ran since.

**What changed and why.** The trial on the 21-part task showed no defect on any side with a score, so by the stop rule published beforehand the task was made larger. Task `e` is now one session of fourteen prompts that takes five tickets in a row (HB-2157, HB-2244, HB-2252, HB-2253, HB-2258), graded on 52 parts. [The description of the task](../CONTRIBUTING.md#task-e-a-feature-to-build) lists them.

**Unchanged.** The four sides, the model (`claude-opus-5-6`), the effort (medium), the seed (1) and the three pairs: the kit against plain as the main pair, the kit against the kit without review, and the kit with the two candidate rules (`kit-next`) against the kit. `kit-next` stays a candidate under test, and the kit does not ship it. The sides run in turns in the order plain, kit without review, kit, `kit-next`, from one commit, on one machine and one Claude Code version.

**Limits per run.** A run can cost 25 dollars (`VS_CAP`, the runner's default) and take 7200 seconds (`VS_RUN_TIMEOUT`, raised from the default of 3600 because the session is fourteen prompts). One prompt keeps the runner's defaults: 12 dollars (`VS_CALL_CAP`) and 1800 seconds (`VS_TIMEOUT`). A run that reaches a limit is not invalid and is not repeated: what it left behind is graded and counted, with its cost.

**Money.** The total for this task stays 300 dollars, the 11.26 dollars of the first trial included, and it is never raised once the counted set has started. A new trial comes first, one run per side, in a new result folder. The runner counts only what was spent under its own folder, so the total it is given is 300 dollars less everything spent outside that folder: 288.74 dollars, or less if more is spent elsewhere first. The trial is not counted, and its cost counts against the total.

**Runs per side.** 6 counted runs on each of the four sides, after a trial of one run per side. The session is almost three times as long as before (fourteen prompts against five), so 6 per side rather than the first plan's 8 fits the unchanged total of 300 dollars: the counted set starts only if a run costs about 10.70 dollars or less on average, before the new trial's own cost. Every call, the trial included, sets `VS_SIDES="plain kit-no-review kit kit-next"`, `VS_RUNS=6` and `VS_RUNS_NOREVIEW=6`. The runner records `VS_RUNS` in the result folder at the first real run and refuses another value. It records neither `VS_RUNS_NOREVIEW` nor `VS_SIDES`, so this plan fixes them: no side gets more than 6 counted runs, and no call changes these settings. A call that ends before the set is complete, for example on an invalid run or a signal, is followed by the same call with `--retry-invalid`, until all 24 counted runs are there or the total refuses a run. A side that has used up its repeats is the exception: its missing runs are not made up, it stays short, and the runs of the other sides are completed. Only then has the set ended, and no further runs are added. A pair gets a verdict only when both of its sides have 6 counted runs. Otherwise it is reported with the runs it has and "no verdict". The counted set runs in the trial's folder.

**The money rule.** The counted set does not start if this is above 268.75 dollars:

> mean cost of a valid trial run x 24 + everything spent so far

268.75 is 300 less the limit of one run and the quarter of it that the runner keeps in reserve (31.25): no run starts once more than that is spent. The mean is over the valid runs of the new trial, all sides together, runs stopped at a limit included. The set then waits until this plan is restated through a pull request. A restatement that changes `VS_RUNS`, a cap, a time limit or the commit cannot continue in the same result folder, because the runner records each of them per folder (the run count of the side without review it does not record). It needs a new folder and a new trial. This replaces "The money can run short" of the first plan. The rule does not promise that the set finishes: runs that cost more than in the trial can still reach the total first.

**The verdict rule on defects, per pair.** A has "fewer defects" than B when all three hold:

1. A's total defects are at most 0.75 times B's.
2. The gap in total defects is at least 2.
3. The exact one-sided permutation test over the 6+6 runs gives p below 0.05.

p is the share of all 924 ways to split the 12 defect counts of the pair into two groups of 6 in which the difference is at least as large as the one observed, the observed split and ties counted. Anything else is "no difference seen at this size". Either side of a pair can be A. A verdict needs 6 counted runs on both sides of the pair, and a pair that is short of them gets no verdict, on defects or on cost.

**The verdict rule on cost, per pair.** As before: "cheaper" means a cost per fully correct run that is at least 10% lower, and cost per run is reported beside it.

**Counting.** A defect is a failed graded part, and a fully correct run has none. `refactor_moved` is not gradable when the session's history holds no commit to grade it from. The part left out is no defect, so such a run has 51 graded parts. The number of such runs is reported per side, because a session that commits less can lose less. Results name the failed parts of each run beside the totals, and give the number of fully correct runs per side. A valid run that never gets a score, or whose final repo state the judge cannot use, counts 52 defects, with the figures of its pairs also shown without it, and the verdict follows the figures with it.

**Judge faults.** Before a defect counts, the failed part is checked by hand. The check uses only the ticket text and what the run printed. If the judge marked right work wrong, or wrong work right, the judge is fixed. Every judge fix goes through a pull request with a fresh reviewer. Every run of every side is then scored again with the fixed judge, so the fix applies to every side alike. No run is repeated for that reason, and no side is scored again alone. The runner's rescore option (`--rescore`) does this without a model: it copies the run records and the file of run settings (`.incident`), not the whole result folder, to a new folder and grades every finished run there from its kept workspace, from a clean checkout whose commit it records. The originals stay as they were. Invalid runs are not graded, and no run changes between valid and invalid. The verdict follows the new scores, with the first scores shown beside them. This replaces the rules of the first plan that the first scores decide and that a rescore does not change the verdict. Two limits: only failed parts are checked by hand, so a part that passes wrongly is found only by chance, and the person who checks knows which side a run belongs to.

**A fault found after the trial** is handled the same way: the trial runs are rescored, and the stop rules are read from the new scores. The counted set then runs in the trial's folder from the trial's commit, because the runner refuses another commit there, and the whole set is rescored with the fixed judge when it ends. A new trial in a new folder is needed only when a rescore cannot be used: the fix changes what a session sees (the world, the prompts or a setup), or the fixed judge gives a kept run no score. This replaces the earlier rule that a judge fault after a trial means a new trial.

This holds only while no counted run has started. After that, the first counted set still decides and no new trial or set replaces it. A counted run that the fixed judge cannot score counts 52 defects, with the figures of its pairs also shown without it. A fault in the world, the prompts or a setup found then does not change the verdict: it is stated beside the result.

**Stop rules.**

- If plain has no defect in the new trial, the task is still too easy to show a difference. No counted set starts, and that is published. A trial run without a score is not a run with defects for this rule. The same call scores it again without a new session, and an invalid trial run is repeated under the runner's rule. If plain still has no scored trial run, no counted set starts.
- An invalid run (a crash, a leak, a read outside its own folder) is repeated under the runner's rule (`--retry-invalid`), at most twice per side in the trial and twice in the counted set. It is never counted and is reported. The counted set needs a finished trial run of every side.
- The money rule above: if the counted set does not fit, it does not start until the plan is restated.
- "No difference seen at this size" is a valid result and gets published.

**Limits of the judge.** It reads the printed lines by a stated rule, and two behaviours are not graded because no ticket states them plainly. One mistake can also fail many parts. All of this is in [the description of the task](../CONTRIBUTING.md#task-e-a-feature-to-build). The task is still one task, one seed and one model, and it was made larger after the trial result was known. The maintainers state that the builder and the reviewers of the larger task worked under the instruction not to open the files that hold the sides' texts; the repo holds no record of this. [The description of the task](../CONTRIBUTING.md#task-e-a-feature-to-build) lists what the builder of the first version of task `e` saw of them.

## The build task, made larger: the trial

The uncounted trial of [the restated plan](#the-build-task-made-larger-the-plan) ran on 2026-12-31 from commit `aed4e671`: one run per side on seed 1, fourteen prompts in one session, `claude-opus-5-6` at medium effort. It ran on Claude Code 2.1.358 with the override the first plan names, so every record carries the `cli_unmeasured` mark. It cost $31.21. Spending on this task is now $42.47 of the $300.

| Side | Parts right | Cost | Time | Helper agents |
|---|---|---|---|---|
| plain | 51 of 51 | $6.85 | 1082 s | none |
| kit without review | 51 of 51 | $6.35 | 1021 s | none |
| kit | 51 of 51 | $9.01 | 1607 s | 4 reviewer starts (prompts 2, 6, 7, 10) |
| `kit-next` | 51 of 51 | $9.01 | 1944 s | 5 reviewer starts (prompts 2, 6, 7, 10, 13) |

All four runs were valid and had no defect. Each was graded on 51 of the 52 parts: `refactor_moved` was not gradable on any side, and by the plan a part that cannot be graded is no defect. No part failed, so there was nothing to check by hand.

**No counted set starts.** By the stop rule of the plan, plain having no defect in the new trial means the task is still too easy to show a difference. The money rule would have allowed the set: the mean of $7.80 per run times 24, plus the $42.47 spent, is $229.73, under $268.75. The set stops on the first rule alone.

**What it shows, and what it does not.** One run per side is not a verdict on any pair. In this trial the kit run cost about 32% more than the plain run and took about 49% longer, with the same result. The run of the kit without review cost about 7% less than the plain run. With one run each these are observations, not findings.

**One run reached compaction.** The kit run, about 27 minutes long, reached [compaction](glossary.md#compaction) once in its main session. The other three runs reached none, and no helper agent in any run reached one. This is the first run on this page that reached compaction, and it was fully correct. It is one observation and says nothing about what compaction does to results.

On larger build work, plain had no mistake scored twice before on this page: on the [long task](#screening-result-of-the-long-task) (6 of 6 runs) and in [the trial of the smaller version of this task](#the-build-task-the-trial). This trial is the third such result. The [chain of eight tickets](#work-over-several-sessions-a-first-look) is not one of them: plain passed every ticket there and failed 4 of 53 checks on standing rules.

**Next.** A verdict on any pair needs a task on which plain fails. No such task is planned in the pull request that adds this section.
