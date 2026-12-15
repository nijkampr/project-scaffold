# The run kit: long builds with many PRs

The run kit is for work that takes many pull requests and several builders at once. For everything smaller, use [daily use](daily-use.md) and skip this page.

Back to the [README](../README.md). Next: [reference](reference.md).

Add it to a repo with `new-project.sh --run`, see [install](install.md#add-the-kit-to-a-repository).

## What you get

`new-project.sh --run` adds, on top of the default files:

- `.claude/handoff.md`: the template for one run's briefing.
- `.claude/builder-rules.md`: how every builder works in this repo.
- `.claude/ci-green.sh`, `.claude/gate.sh` and `.claude/gate.conf`: the two CI scripts and the per-repo defaults for the gate (`CI_CHECK`, `CI_APPROVAL_LABEL`), both lines commented out.
- `.claude/pr-text-check.sh`: the check of the PR title and description before the merge, see [the PR text check](#the-pr-text-check).
- `docs/personas/`: the review personas.
- `docs/adr/`, `docs/brief-template.md` and `.claude/check-adrs.sh`: the ADR folder, the brief template and the check, the same files as `new-project.sh --docs` adds. Leave them out with `--run --no-docs`. `--docs` and `--no-docs` together are an error (exit 2). See [decisions and docs](decisions-and-docs.md).

## Start a run

**You do not copy the handoff file and fill it in by hand. You ask Claude to write it.** In the main session:

> Write a handoff for <goal> from .claude/handoff.md. Read CLAUDE.md and the ADRs and docs that bind this work first, and list them in the handoff. Create the progress log for this run. Ask me what is unclear and how long CI usually takes (that decides the Review starts line), then stop.

Claude reads the template and the repo, writes `.claude/handoff-<topic>.md`, creates the progress log named on its `Progress log:` line (for example `.claude/PROGRESS-<topic>.md`, from `.claude/PROGRESS.md`) and asks you what it could not work out: the goal's edges, the budget, who may merge and how long CI usually takes. Answer, read the handoff, fix what is wrong.

Then start a **fresh session** and say:

> Read .claude/handoff-<topic>.md and execute it. Start now.

Fresh means the new session holds only the handoff, not the conversation that wrote it. (The handoff file briefs a whole run. The `handoff` skill is the smaller habit of leaving any repo resumable, see [daily use](daily-use.md#leaving-and-coming-back).) The handoff and the progress log carry everything the run needs, so the run survives a summary or a restart days later.

Fill in `.claude/builder-rules.md` once per repo: the test and lint commands, the branch name pattern and the base branch. Every builder reads it.

## Rules of engagement

Every handoff file has a section called **Rules of engagement**. It lists the documents that bind this run, one line each on what they decide, so every agent reads the same ones:

- **`CLAUDE.md`**: the repo's instructions.
- **ADRs** (architecture decision records) in `docs/adr/`: written decisions about how the system is built. They are binding, and only a human changes them. The index in `docs/adr/README.md` lists them with their status: Claude lists the accepted ones.
- **Other docs the run has to obey**: a design, a spec, an API contract, a security policy.

The rule in the template: **an ADR is binding. If the work needs to break one, stop and ask the owner.** A builder that finds an ADR in the way reports it to the coordinator, and the coordinator asks you. Nobody works around it.

This is why Claude reads the ADRs before it writes the handoff: the list in the handoff is only as good as what Claude found.

## Who does what

- **Coordinator** (the main session): plans, starts builders, runs `ci-green.sh` in the background, runs `gate.sh`, starts reviewers, merges if you allow it, keeps the progress log and posts every update on the tickets.
- **Builders** (`implementer`): one ticket each, in its own **worktree**, following `builder-rules.md`. They stop at "pushed, PR open, local checks green" and report to the coordinator: PR number, [head SHA](glossary.md#head-sha), test result, anything unfinished. They do not edit the progress log (a question for you goes to the coordinator, who writes it there), wait for CI, merge or post on tickets.
- **Reviewer** (`reviewer`): once per PR, on the finished change, fresh every round. When it starts is set by the `Review starts` line in the handoff: in parallel with CI (the default) or after CI is green. It runs the code in a scratch copy from the first round (see [daily use](daily-use.md#one-review-at-the-end)) and marks each verdict `executed` or `read only`.
- **Readers** (`scout`, `analyst`): when the material is big and only the conclusion matters.

A worktree is a second checkout of the repo in another folder (`git worktree add`). Builders each get one, so they do not overwrite each other. `builder-rules.md` puts them outside the repo, for example `../wt-<ticket>`.

**The progress log.** From the moment the run starts, the coordinator keeps the log by itself: item, status, PR, head SHA, CI result, merge SHA, decisions, what is blocked on you. Builders report to the coordinator and never edit it. Their worktree has its own copy, so an edit there would land in their PR and collide with the other builders.

## The loop

<p align="center">
  <img src="assets/run-kit-review.svg" width="940" alt="Builder, reviewer, CI and gate on one pull request. You tell the coordinator to read the handoff and execute it. The coordinator gives the implementer a ticket, a worktree and the builder rules. The implementer pushes, opens the PR and returns the PR number and head SHA. The coordinator runs ci-green.sh in the background and CI answers RESULT GREEN on that head. A fresh reviewer gets the diff and the personas and returns a verdict per persona. If a finding blocks, the implementer fixes it and pushes, CI runs again and a new reviewer looks. Then the coordinator runs gate.sh with the PR and the SHA, CI answers exit 0 on the same head, and the coordinator hands the merge to you or merges itself if allowed.">
</p>

1. The coordinator gives a ticket to an `implementer` with the worktree path and the handoff file.
2. The builder works tests first, pushes, opens the PR and reports the PR number and head SHA.
3. The coordinator starts `.claude/ci-green.sh <pr> <pushed sha>` in the background and carries on with something else.
4. The coordinator starts one fresh `reviewer` with the diff, the ticket and one to three personas. By default that happens at once, in parallel with CI. If the handoff says "after CI is green", it waits for `ci-green.sh` to report green on that head.
5. If the reviewer finds something that blocks, or CI goes red, the builder fixes it, pushes, and CI runs again on the new head. A **new** reviewer looks at the new head. After two review rounds in a row that end in "fix needed", the coordinator hands the next fix to a fresh builder, briefed from the progress log and the review findings, because the first builder's context is large by then.
6. Before the merge the coordinator runs `gate.sh <pr> <sha the reviewer saw>`. It fails when CI is not green or the PR moved since the review. Run it from [the gate worktree](#the-gate-worktree), not from the PR's branch.
7. Read the PR text with `.claude/pr-text-check.sh <pr>`: it fails on pasted tool output, a Claude sign-off or an empty description, see [the PR text check](#the-pr-text-check).
8. Merge:

```bash
.claude/gate.sh <pr> <sha the reviewer saw> && .claude/pr-text-check.sh <pr> && gh pr merge <pr> --squash --match-head-commit <sha the reviewer saw>
```

Add the merge method your repo uses to the second command (`--squash`, `--merge` or `--rebase`).

**A review that runs the change takes longer.** Plan for it: a round with several mutation runs can take half an hour or more. Every test run of a reviewer has a time limit, and it stops what it started before it reports.

**If you limit the reviewer.** If you tell a reviewer not to run things (the test suite, say, because something else is using the machine), it says so at the top of its verdict and marks the lenses it could not run `read only`. A pass like that means less. The coordinator makes up for it: a later round, before the merge, where a reviewer runs the change in a scratch copy.

**Review in parallel or after CI.** Parallel saves the CI wait on every round. It costs one wasted review when CI goes red, because the fix is a new head and needs a new reviewer. After CI is green fits fast CI, or changes that often fail in CI. It is a choice per project, written in the handoff (the coordinator acts on it, `gate.sh` does not). Claude asks for the usual CI time when it writes the handoff. The merge rule is the same either way: CI green and the review passed on the same SHA, checked by `gate.sh` and merged with `--match-head-commit`.

`--match-head-commit` makes GitHub refuse the merge if a new commit arrived after the check, so the guard holds even in the seconds between the two commands. The handoff says who may merge: you only, or the coordinator once the review passed.

## One PR, start to merge

One pull request, from the request to the merge, with what the scripts print. The names and numbers are made up. The JSON lines are the real output of the scripts, run against a fake `gh`.

**1. You ask for the handoff, a fresh session executes it.** The prompts are the two in [Start a run](#start-a-run). Claude writes `.claude/handoff-search.md` and `.claude/PROGRESS-search.md`. The lines that matter in the handoff:

```text
Progress log: .claude/PROGRESS-search.md
Goal: notes can be searched by title and body.
Review starts: in parallel with CI. Usual CI time: 6 minutes.
Who may merge: the coordinator when the review passed.
Open work: 1. search-api   2. search-ui (needs 1)
```

**2. The builder reports.** The coordinator gives `search-api` to an `implementer`, which works in its own worktree, opens PR 12 and stops:

> PR 12, head 4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39. 41 tests, all green locally. Not done: the empty query returns every note, the ticket does not say what it should do.

**3. The coordinator waits for CI in the background and starts the review at once.** It passes the SHA it was given:

```bash
.claude/ci-green.sh 12 4f2a9c1 > "$TMPDIR/ci-12.log" 2>&1 &
```

Then it starts one fresh `reviewer` on the diff, the ticket and two personas. The progress log now says:

| Item | Status | PR | Head | CI | Merged | Notes |
|---|---|---|---|---|---|---|
| search-api | in review | 12 | 4f2a9c1 | waiting | | review round 1 running next to CI |
| search-ui | todo | | | | | needs search-api |

**4. CI finishes.** The log file holds one line when `ci-green.sh` is done:

```text
RESULT 12 GREEN {"verdict":"GREEN","head":"4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39","merge":"CLEAN","not_green":[]}
```

Exit 0 means CI is green on that head. It does not mean the PR may merge.

**5. The reviewer answers** with a verdict per persona, see [the sample verdict](daily-use.md#one-review-at-the-end). Both pass. If one had said "fix needed", the builder would fix and push, the head would change, CI would run again and a new reviewer would look at the new head.

**6. The gate, from the gate worktree.** The coordinator passes the SHA the reviewer saw:

```text
$ cd ../gate-wt && .claude/gate.sh 12 4f2a9c1
{"verdict":"GREEN","head":"4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39","merge":"CLEAN","not_green":[]}
```

**7. The merge**, with the same SHA, so GitHub refuses it if a commit arrived in the meantime:

```bash
gh pr merge 12 --squash --match-head-commit 4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39
```

The coordinator writes the merge SHA in the log, sets `search-api` to done, and gives `search-ui` to the next builder.

**When it does not go that way,** the gate says so in the first field. The two you will meet most:

```text
{"verdict":"RED","head":"4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39","merge":"CLEAN","not_green":[{"name":"test","state":"FAILURE"},{"name":"ci-ok","state":"FAILURE"}]}
{"verdict":"HEAD_MOVED","head":"9b1e0c7d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39","merge":"CLEAN","not_green":[]}
```

`RED` lists the checks that failed in `not_green`: the builder fixes them. `HEAD_MOVED` means a commit arrived after the review: the review belongs to the old head, so a new reviewer looks at the new one.

## The CI scripts

Builders and reviewers never poll CI: every poll re-reads their whole context. Only the coordinator waits, with two scripts.

**`ci-green.sh <pr> [expected-head-sha]` waits.** It asks `gate.sh` every 30 seconds, for two hours at most, until CI is finished, and prints `RESULT <pr> <verdict> <gate output>`. Start it in the background, with the output in your temp folder so it does not land in the worktree: `.claude/ci-green.sh 12 abc1234 > "$TMPDIR/ci-12.log" 2>&1 &`. Right after a push pass the SHA you pushed (7 to 40 hex characters), because GitHub can still show the previous head for a moment. It only asks `gate.sh --ci-only`, which skips the approval label: exit 0 means "CI is green", never "may merge". The intervals, the limits and every other rule of the two scripts (exit codes, how a label goes stale, the Sonar line) are in the [reference](reference.md#what-the-two-scripts-do-rule-by-rule).

**`gate.sh <pr> [expected-head-sha]` looks once** and prints one line of JSON: `verdict`, `head`, `merge` (printed, not judged) and `not_green`. It is the call before the merge. Pass the SHA the reviewer saw and it fails when the PR has moved. The PR has to be a number, or both scripts stop with exit 2 before `gh` is called.

| Verdict | `gate.sh` exit | Means |
|---|---|---|
| `GREEN` | 0 | CI is green on the head (and the label is there, when you set one) |
| `RED` | 1 | A deciding check failed. `not_green` names it |
| `CLOSED`, `MERGED` | 1 | The PR is not open |
| `HEAD_MOVED` | 1 | The head is not the SHA you passed |
| `NOT_APPROVED` | 1 | CI is green, `CI_APPROVAL_LABEL` is set and the label is missing or stale. See [troubleshooting](troubleshooting.md#gatesh-says-not_approved) |
| `PENDING` | 3 | A deciding check is still running |
| `NO_CHECKS` | 3 | No checks yet. `ci-green.sh` keeps waiting |
| `CHECK_NOT_FOUND` | 3 | `CI_CHECK` names a check the head does not have. `checks_found` lists the ones that exist |

The tests run in that order: a PR that is not open or has moved wins over red, and red wins over pending. `ci-green.sh` returns the same codes, but exits 2 for a malformed SHA or a `CI_CHECK` that still does not exist after `CI_GREEN_GRACE` seconds (300), and 3 when CI was not finished after the time limit.

**`CI_CHECK`.** If your repo has one required [summary check](glossary.md#summary-check), set `CI_CHECK` to its name, for example `export CI_CHECK=all-checks`. Then only that check counts. Without it every check counts, and a builder can turn the gate green by removing the failing job, because a deleted check is not there to fail. For every run in which agents open the PRs, set it, and review changes to workflows. A summary check registers last, so `ci-green.sh` does not run the grace clock while any other check on the head is still pending. Defaults for both settings live in `.claude/gate.conf`, see the [reference](reference.md#ci_check-and-ci_approval_label).

**`CI_APPROVAL_LABEL`.** The handoff says who may merge. To have the gate enforce it, export `CI_APPROVAL_LABEL` (for example `approved`). The owner sets the label when satisfied, or the coordinator sets it after the review passed on the current head, if the owner says so. Builders and reviewers never add or remove the approval label: they use the same `gh` login as the coordinator, so the gate cannot tell who set it. A label only counts when it was added after the last push, so after a push take it off and put it on again, because adding a label that is already there makes no new label event: `gh pr edit <pr> --remove-label <label>`, then `gh pr edit <pr> --add-label <label>`. When the gate cannot tell (a fork, a failed call) it fails closed with `unknown`.

Run the gate from a copy of the default branch, not from the PR's branch: that is the next section.

### The gate worktree

The main checkout may sit on a branch that has no kit files, and the PR's worktree is the wrong place to judge the PR. Keep a small detached worktree of the default branch for the gate and run `.claude/ci-green.sh` and `.claude/gate.sh` from there. Waiting with `ci-green.sh` from the PR's worktree is fine for convenience, but the gate call that decides the merge runs from the default branch's copy. This is the one place the recipe lives: the handoff template and the header of `gate.sh` point here.

```bash
git fetch origin
git worktree add --detach <folder> origin/<default branch>      # once
git -C <folder> fetch origin                                     # before each use
git -C <folder> checkout --detach origin/<default branch>
cd <folder> && .claude/gate.sh <pr> <sha the reviewer saw>
```

**The first PR of a repo.** The default branch has no `.claude/gate.sh` yet, so the worktree has nothing to run. Until the kit is merged, run the kit's own copy from inside any worktree of the repo: `bash <scaffold folder>/template-run/.claude/gate.sh <pr> <sha>`, and the same for `ci-green.sh`. The repo's `gate.conf` is not read then (it is read from next to the script), so export `CI_CHECK` and `CI_APPROVAL_LABEL` yourself. Review the workflow files of that PR by hand: nothing independent judges them. After the merge, make the gate worktree as above.

**`gh` needs the repo.** `gate.sh` calls `gh pr view <pr>`, which finds the repository from the git remote of the folder you run it in. The gate worktree has to belong to your clone (`git worktree add` shares its remotes), or be a clone itself, and `gh` has to be logged in. Check once with `cd <folder> && gh pr view <pr> --json number`. With several remotes, run `gh repo set-default` there. Without a repo context `gate.sh` stops with exit 2 and "gh could not read PR".

### The PR text check

**`pr-text-check.sh <pr>`** reads the title and the description of a PR and exits 1, with one line per finding, on:

- pasted tool output: a line that starts with a lower-case `hint: ` (`gh` and `git` print these), or with `remote: ` and then what `git push` prints (Create a pull request, Resolving deltas, Counting, Compressing, Enumerating, Writing, Total, To create, a URL, or nothing). It is flagged also inside a code block or after `> `, because that is pasted output. These two take no list or emphasis markers and are case sensitive, so `Hint: run it`, `**Hint:** run it` and `- Remote: origin is renamed` are prose and pass, and so does a mention in the middle of a sentence. The continuation lines of gh's wait hint (the indented `gh event listen` line and the list under it) are not flagged on their own: the first line comes with them;
- a Claude sign-off: a `Co-Authored-By` trailer with a Claude name and an anthropic.com address, or with the `noreply@anthropic.com` address alone (a person called Claude Monet passes); a line that starts with "Generated with" or "Generated by" and then Claude or Claude Code; a `Claude-Session` line; or a link to a real session (`claude.ai/code/session_...`, `claude.ai/chat/<uuid>`, `claude.ai/share/<uuid>`). The plain words "claude.ai connector" and a docs URL such as `claude.ai/docs/sessions-and-projects` pass;
- an empty description.

**A finding is a line that is the thing, not a sentence that mentions it.** The line may start with list, quote or emphasis markers (`-`, `*`, `>`, `_`, `#`), spaces and an emoji, then the words. A sentence that quotes a phrase, or a phrase in backticks, passes, so a PR that documents this check does not fail it. The session links are the exception: they count anywhere in a line. What it lets through on purpose: a numbered line (`1. Generated with Claude Code`), a link around the whole phrase, and a Claude trailer with a GitHub noreply address. When it fails, it says how to mention such a text on purpose: in the middle of a sentence or in backticks.

Exit codes: 0 clean, 1 a finding, 2 usage, a missing tool or a `gh` error. The coordinator runs it before the merge, in the merge line above. If it fails, fix the text with `gh pr edit <pr> --body-file <file>` and run it again.

**`gate.sh` does not call it.** The gate answers one question, is CI green on this head, and its verdict line and exit codes stay as they are. The text check is a separate step, because a PR can be green and still carry a pasted hint.

**Why the JSON goes through a file.** `gh` prints its hints on stderr. A shell wrapper or an agent tool that merges stderr into stdout puts the hint in front of the JSON, and the parse fails: that happened with `gh pr view --json` in another project. So the script writes the answer of `gh pr view --json title,body` to a file, stderr to another, and reads the JSON from the first `{` on. Do the same in your own scripts: `gh pr view 12 --json title,body > pr.json 2> pr.err`, or `--jq` into a file, and parse the file.

**Without a network.** `pr-text-check.sh --file <path> [--title <text>]` checks a text you give it, `--file -` reads stdin. The tests use this.

## Budget

The handoff file has a Budget section: a hard cap, a point to park and a point to stop new work. Take a baseline at the start. The coordinator reads spend from `/cost` or your usage page. Size the cap for the work: a cap that is too small makes Claude stop early.
