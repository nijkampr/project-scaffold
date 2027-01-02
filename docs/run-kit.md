# The run kit: long builds with many PRs

The run kit is for work that takes many pull requests and several builders at once. For everything smaller, use [daily use](daily-use.md) and skip this page.

Back to the [README](../README.md). Next: [golden cases](golden.md).

Add it to a repo with `new-project.sh --run`, see [install](install.md#add-the-kit-to-a-repository).

## What you get

`new-project.sh --run` adds, on top of the default files:

- `.claude/handoff.md`: the template for one run's briefing.
- `.claude/builder-rules.md`: how every builder works in this repo.
- `.claude/ci-green.sh`, `.claude/gate.sh` and `.claude/gate.conf`: the two CI scripts and the per-repo defaults for the gate (`CI_CHECK`, `CI_APPROVAL_LABEL`, `CI_APPROVAL_ACTORS`), all commented out.
- `.claude/pr-text-check.sh`: the check of the PR title and description before the merge, see [the PR text check](#the-pr-text-check).
- `docs/adr/`, `docs/brief-template.md` and `.claude/check-adrs.sh`: the ADR folder, the brief template and the check, the same files as `new-project.sh --docs` adds. Leave them out with `--run --no-docs`. `--docs` and `--no-docs` together are an error (exit 2). See [decisions and docs](decisions-and-docs.md).

The review personas are not copied into the repo. The `reviewer` reads the installed ones in `~/.claude/personas/`, or `docs/personas/` when the repo has that folder. Add `--personas` for a copy your team shares and edits.

## Start a run

**You do not copy the handoff file and fill it in by hand. You ask Claude to write it.** In the main session:

> Write a handoff for <goal> from .claude/handoff.md. Read CLAUDE.md and the ADRs and docs that bind this work first, and list them in the handoff. Create the progress log for this run. Ask me what is unclear and how long CI usually takes (for the Usual CI time line), then stop.

Claude reads the template and the repo, writes `.claude/handoff-<topic>.md`, creates the progress log named on its `Progress log:` line (for example `PROGRESS-<topic>.md` at the repo root, in the shape of `PROGRESS.md`) and asks you what it could not work out: the goal's edges, the budget, who may merge and how long CI usually takes. Answer, read the handoff, fix what is wrong.

The handoff file stays under `.claude/`: it is written while you are there to answer, and the run only reads it. The log is at the root because the run writes it, see [which sessions can write the log](daily-use.md#which-sessions-can-write-the-log).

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

- **Coordinator** (the main session): plans, starts builders, runs `ci-green.sh` in the background, runs `gate.sh`, runs the review check on each PR, starts reviewers, merges if you allow it, keeps the progress log and posts every update on the tickets.
- **Builders** (`implementer`): one ticket each, in its own **worktree**, following `builder-rules.md`. They stop at "pushed, PR open, local checks green" and report to the coordinator: PR number, [head SHA](glossary.md#head-sha), test result, anything unfinished. They do not edit the progress log (a question for you goes to the coordinator, who writes it there), wait for CI, merge or post on tickets.
- **Reviewer** (`reviewer`): on every PR for which [a reviewer is due](#which-pull-requests-get-a-review), once on the finished change, fresh every round. It starts in parallel with CI, unless the owner wrote something else on the `Review starts` line of the handoff. It runs the code in a scratch copy from the first round (see [daily use](daily-use.md#one-review-at-the-end)) and marks each verdict `executed` or `read only`.
- **Readers** (`scout`, `analyst`): when the material is big and only the conclusion matters.

A worktree is a second checkout of the repo in another folder (`git worktree add`). Builders each get one, so they do not overwrite each other. `builder-rules.md` puts them outside the repo, for example `../wt-<ticket>`.

**The progress log.** From the moment the run starts, the coordinator keeps the log by itself. It holds only what git, GitHub and the tickets cannot tell a fresh session: a question for you, a decision and why, work left open, and which head passed review. It is not a status board: PR, head, CI result and merge are on GitHub. Builders report to the coordinator and never edit it. Their worktree has its own copy, so an edit there would land in their PR and collide with the other builders.

## Which pull requests get a review

Not every one. For each pull request the coordinator runs [the review check](reference.md#the-review-check) and lists the files, in the PR's worktree, at the head the builder reported and with nothing uncommitted. `<base>` is the branch the PR targets, and the merge base is the commit the PR branch started from on it:

```bash
git fetch -q origin && bash ~/.claude/lib/review-needed.sh "$(git merge-base origin/<base> HEAD)"
git diff --name-only --no-renames "$(git merge-base origin/<base> HEAD)" HEAD
```

**No reviewer is due** only when all of these hold:

- the check says `review: no`. It says yes above 200 changed lines of code and tests, on a path listed in `.claude/review-paths`, and when the change cannot be measured,
- the file list names nothing under `.github/`, `.claude/` or `docs/personas/`, and no `CLAUDE.md` or `AGENTS.md`. Those files can alter what judges the run, and the check never counts markdown,
- the PR had no reviewer yet. A PR that had one gets a new reviewer for every new head: a fix for a finding that blocked (the reviewer is told the finding), a red CI, a merge of the base branch,
- the `Reviewed PRs` line of the handoff does not say "every PR".

In every other case a fresh `reviewer` reviews the PR. When no reviewer is due, the PR still needs green CI and `gate.sh` on that head SHA before the merge, and the coordinator writes "not reviewed" with the script's reason in the progress log and on the ticket. A PR that had no reviewer and gets a new head is checked again. Without the script the coordinator decides by hand with the same rule.

**What you give up.** A small change in an unattended run is merged on green CI without a second reader. The check counts lines and matches paths, so it cannot tell that ten lines are dangerous, and it measures each PR on its own, so several small PRs are never added up. Markdown is not counted, so a large rewrite of a design or a doc outside the files listed above gets no reviewer. List the folders that matter in `.claude/review-paths`. To have every PR reviewed, write "every PR" on the `Reviewed PRs` line of the handoff.

## The loop

The figure shows one round on one pull request for which a reviewer is due. The reviewer starts at once, in parallel with CI.

<p align="center">
  <img src="assets/run-kit-review.svg" width="940" alt="You tell the coordinator to read the handoff and execute it. The coordinator sends the implementer a ticket, a worktree and the builder rules. The implementer pushes and opens the PR and returns the PR number and head SHA. The coordinator runs the review check, which answers yes or no. Then, by default, two things happen at the same time: the coordinator runs ci-green.sh in the background and CI answers RESULT GREEN on that head, and, when a reviewer is due, a fresh reviewer gets the diff and the personas and returns a verdict per persona. When none is due, no reviewer starts. If the handoff says review after CI is green, the reviewer starts after the green result. Only if CI went red or a finding blocks, the implementer fixes it and pushes, CI runs again and a new reviewer looks at the new head, or, for a PR that had no review, the check runs again. Then the coordinator runs gate.sh with the PR and the SHA, CI answers exit 0 with the same head, and the coordinator hands the merge to you, or merges itself if allowed.">
</p>

1. The coordinator gives a ticket to an `implementer` with the worktree path and `.claude/builder-rules.md`.
2. The builder works tests first, pushes, opens the PR and reports the PR number and head SHA.
3. The coordinator starts `.claude/ci-green.sh <pr> <pushed sha>` in the background and carries on with something else.
4. The coordinator runs [the review check](#which-pull-requests-get-a-review). When a reviewer is due it starts one fresh `reviewer` with the diff, the ticket and one to three personas. That happens at once, in parallel with CI. If the owner wrote "after CI is green" in the handoff, it waits for `ci-green.sh` to report green on that head.
5. If the reviewer finds something that blocks, or CI goes red, the builder fixes it, pushes, and CI runs again on the new head. A **new** reviewer looks at the new head. After two review rounds in a row that end in "fix needed", the coordinator hands the next fix to a fresh builder, briefed from the progress log and the review findings, because the first builder's context is large by then.
6. Before the merge the coordinator runs `gate.sh <pr> <sha the reviewer saw>`. When no reviewer is due, that SHA is the head the check ran on, here and in the merge. It fails when CI is not green or the PR moved since the review. Run it from [the gate worktree](#the-gate-worktree), not from the PR's branch.
7. Read the PR text with `.claude/pr-text-check.sh <pr>`: it fails on pasted tool output, a Claude sign-off or an empty description, see [the PR text check](#the-pr-text-check).
8. Merge:

```bash
.claude/gate.sh <pr> <sha the reviewer saw> \
  && .claude/pr-text-check.sh <pr> \
  && gh pr merge <pr> --squash --match-head-commit <sha the reviewer saw>
```

Replace `--squash` with the merge method your repo uses.

**A review that runs the change takes longer.** Plan for it: a round with several [mutation runs](glossary.md#mutation-run) can take half an hour or more. Every test run of a reviewer has a time limit, and it stops what it started before it reports.

**If you limit the reviewer.** If you tell a reviewer not to run things (the test suite, say, because something else is using the machine), it says so at the top of its verdict and marks the lenses it could not run `read only`. A pass like that means less. The coordinator makes up for it: a later round, before the merge, where a reviewer runs the change in a scratch copy.

**Review runs in parallel with CI.** That saves the CI wait on every round. It costs one wasted review when CI goes red, because the fix is a new head and needs a new reviewer. An owner who wants the reviewer to wait writes "after CI is green" on the `Review starts` line (the coordinator acts on it, `gate.sh` does not). Claude asks for the usual CI time when it writes the handoff, for the `Usual CI time` line, which the wait for CI and the time budget use. The merge rule is the same either way: `gate.sh` checks CI and the head SHA (and the label, when you set one), and the merge uses `--match-head-commit`. That a review passed on that SHA is the coordinator's entry in the progress log, or the label: the gate does not know. For a PR with no reviewer due, the entry says "not reviewed" and why.

`--match-head-commit` makes GitHub refuse the merge if a new commit arrived after the check, so the guard holds even in the seconds between the two commands. The handoff says who may merge: you only, or the coordinator once the review passed on the head or no reviewer is due.

## One PR, start to merge

One pull request, from the request to the merge, with what the scripts print. The names and numbers are made up. The JSON lines are the real output of the scripts, run against a fake `gh`.

**1. You ask for the handoff, a fresh session executes it.** The prompts are the two in [Start a run](#start-a-run). Claude writes `.claude/handoff-search.md` and `PROGRESS-search.md`. The lines that matter in the handoff:

```text
Progress log: PROGRESS-search.md
Goal: notes can be searched by title and body.
Review starts: in parallel with CI. Usual CI time: 6 minutes.
Who may merge: the coordinator when the review passed on the head or no reviewer is due.
Open work: 1. search-api   2. search-ui (needs 1)
```

**2. The builder reports.** The coordinator gives `search-api` to an `implementer`, which works in its own worktree, opens PR 12 and stops:

> PR 12, head 4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39. 41 tests, all green locally. Not done: the empty query returns every note, the ticket does not say what it should do.

**3. The coordinator waits for CI in the background, runs the review check and starts the review at once.** It passes `ci-green.sh` the SHA it was given:

```bash
.claude/ci-green.sh 12 4f2a9c1 > "$TMPDIR/ci-12.log" 2>&1 &
```

The review check, run in the builder's worktree, prints `review: yes (312 lines, over 200)`, so it starts one fresh `reviewer` on the diff, the ticket and two personas. With no reviewer due, there would be no step 5: the log would say "not reviewed" with the reason, and the gate would get the head the check ran on. The builder left a question, so the progress log gets one line:

```markdown
## Blocked / needs the owner

- search-api: the ticket does not say what an empty query returns.
```

**4. CI finishes.** The log file holds one line when `ci-green.sh` is done (wrapped here):

```text
RESULT 12 GREEN {"verdict":"GREEN","head":"4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39",
  "repo":"you/project","merge":"CLEAN","not_green":[],"gate_conf":"/Users/you/project/.claude/gate.conf",
  "ci_check":null,"ci_approval_label":null}
```

Exit 0 means CI is green on that head. It does not mean the PR may merge.

**5. The reviewer answers** with a verdict per persona, see [the sample verdict](daily-use.md#one-review-at-the-end). Both pass, and the coordinator appends one line to the log: review round 1 passed on 4f2a9c1. If one had said "fix needed", the builder would fix and push, the head would change, CI would run again and a new reviewer would look at the new head.

**6. The gate, from the gate worktree.** The coordinator passes the SHA the reviewer saw, or with no reviewer due, the head the check ran on. The answer is one line, wrapped here:

```text
$ cd ../gate-wt && .claude/gate.sh 12 4f2a9c1
{"verdict":"GREEN","head":"4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39",
  "repo":"you/project","merge":"CLEAN","not_green":[],"gate_conf":"/Users/you/gate-wt/.claude/gate.conf",
  "ci_check":null,"ci_approval_label":null}
```

**7. The merge**, with the same SHA, so GitHub refuses it if a commit arrived in the meantime:

```bash
gh pr merge 12 --squash --match-head-commit 4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39
```

The coordinator writes the merge SHA in the log, sets `search-api` to done, and gives `search-ui` to the next builder.

**When it does not go that way,** the gate says so in the first field. The two you will meet most. Each is one line in the real output, wrapped here:

```text
{"verdict":"RED","head":"4f2a9c1d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39","repo":"you/project",
  "merge":"CLEAN","not_green":[{"name":"test","state":"FAILURE"},{"name":"ci-ok","state":"FAILURE"}],"gate_conf":"/Users/you/gate-wt/.claude/gate.conf",
  "ci_check":null,"ci_approval_label":null}
{"verdict":"HEAD_MOVED","head":"9b1e0c7d8e7b6a5f4e3d2c1b0a9f8e7d6c5b4a39",
  "repo":"you/project","merge":"CLEAN","not_green":[],"gate_conf":"/Users/you/gate-wt/.claude/gate.conf",
  "ci_check":null,"ci_approval_label":null}
```

`RED` lists the checks that failed in `not_green`: the builder fixes them. `HEAD_MOVED` means a commit arrived after the review or the check. A review belongs to its head, so a new reviewer looks at the new one. A PR that had no review is checked again.

## The CI scripts

Builders and reviewers never poll CI: every poll re-reads their whole context. Only the coordinator waits, with two scripts.

**`ci-green.sh <pr> [expected-head-sha]` waits.** It asks `gate.sh` every 30 seconds, for two hours at most, until CI is finished, and prints `RESULT <pr> <verdict> <gate output>`. Start it in the background, with the output in your temp folder so it does not land in the worktree: `.claude/ci-green.sh 12 abc1234 > "$TMPDIR/ci-12.log" 2>&1 &`. Right after a push pass the SHA you pushed (7 to 40 hex characters), because GitHub can still show the previous head for a moment. It only asks `gate.sh --ci-only`, which skips the approval label: exit 0 means "CI is green", never "may merge". The intervals, the limits and every other rule of the two scripts (exit codes, how a label goes stale, the Sonar line) are in [rule by rule](#the-ci-scripts-rule-by-rule), further down this page.

**`gate.sh <pr> [expected-head-sha]` looks once** and prints one line of JSON: `verdict`, `head`, `merge` (printed, not judged) and `not_green`. It is the call before the merge. Pass the SHA the reviewer saw (with no reviewer due, the head the check ran on) and it fails when the PR has moved. The PR has to be a number, or both scripts stop with exit 2 before `gh` is called. Only `--help` is different: both print the usage and exit 0.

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

The figure shows that order as a flow, with the output of `gate.sh` for four of the cases, run against a fake `gh`.

<p align="center">
  <img src="assets/gate-verdicts.svg" width="940" alt="gate.sh runs seven tests from the top, and the first one that applies decides. 1 Is the PR open? If not, the verdict is CLOSED or MERGED, exit 1. 2 Is the head the SHA you passed? If not, HEAD_MOVED, exit 1. 3 Did a deciding check fail? Then RED, exit 1. Deciding means the one check named in CI_CHECK, or every check when it is not set. 4 Is a deciding check still running? Then PENDING, exit 3. 5 Did a deciding check succeed? If not, CHECK_NOT_FOUND, exit 3, when CI_CHECK is set and no check has that name, otherwise NO_CHECKS, exit 3. 6 Is CI_APPROVAL_LABEL set? If not, GREEN, exit 0. 7 Was the label added after the last push? If so GREEN, exit 0, otherwise NOT_APPROVED, exit 1, with the state missing, stale or unknown. Below the flow is the real output for a green PR, a red one, a moved head and a missing label.">
</p>

**`CI_CHECK`.** If your repo has one required [summary check](glossary.md#summary-check), set `CI_CHECK` to its name, for example `export CI_CHECK=all-checks`. Then only that check counts. Without it every check counts, and a builder can turn the gate green by removing the failing job, because a deleted check is not there to fail. For every run in which agents open the PRs, set it, and review changes to workflows. `gate.conf` ships with the line commented out, because only you know the name, and `new-project.sh --run` says so at the end. Builders are told never to edit a workflow file or a gate file unless the ticket asks for it, and the reviewers block a diff that does. A summary check registers last, so `ci-green.sh` does not run the grace clock while any other check on the head is still pending. Defaults for both settings live in `.claude/gate.conf`, see the [reference](reference.md#ci_check-and-ci_approval_label).

**`CI_APPROVAL_LABEL`.** The handoff says who may merge. To have the gate enforce it, export `CI_APPROVAL_LABEL` (for example `approved`). The owner sets the label when satisfied, or the coordinator sets it after the review passed on the current head, or when no reviewer is due for it, if the owner says so. The handoff has an "Approval label set by" line that says which. Builders and reviewers never add or remove the approval label: they use the same `gh` login as the coordinator, so the gate cannot tell who set it. A label only counts when it was added after the last push, so after a push it has to come off and go on again, because adding a label that is already there makes no new label event: `gh pr edit <pr> --remove-label <label>`, then `gh pr edit <pr> --add-label <label>`. If the owner sets the label, the coordinator never runs these two commands: on NOT_APPROVED it stops and asks the owner. If the coordinator sets it, it runs them after a reviewer passed the new head, or when no reviewer is due for it. When the gate cannot tell (a fork, a failed call) it fails closed with `unknown`.

**What the gate can know about who set the label, and what it cannot.** GitHub's label event carries the login that added the label, and the gate puts it in `labeled_by` (`null` when the event has none). By default it does not look at it: the label is a convention, and a bot, a workflow, `gh pr create --label approved` and anyone with triage rights all pass, because their label event is newer than the push. Set `CI_APPROVAL_ACTORS=owner,coordinator` (environment or `gate.conf`) and the newest label event has to come from one of those logins, compared without regard to case, or the state is `unknown` and the verdict `NOT_APPROVED`. What it still cannot know: a login is not a person. When the owner, the coordinator and the builders share one `gh` login, which is how the run kit works by default, a builder that labels the PR looks the same as the owner. The list only separates people and bots that have their own login. For a real control, give builders a login of their own and list just the owner's, or use GitHub's branch protection and required reviews.

The figure shows why: the label counts only when its event is newer than the last push.

<p align="center">
  <img src="assets/label-timeline.svg" width="940" alt="Two timelines. In the first, a push of 4f2a9c1 comes first, then the label approved, and the gate says GREEN. In the second, the label approved comes first, then a push of 9b1e0c7, and the gate says NOT_APPROVED, stale. Then you remove the label and add it again, and the gate says GREEN.">
</p>

Run the gate from a copy of the default branch, not from the PR's branch: that is the next section.

### The gate worktree

The main checkout may sit on a branch that has no kit files, and the PR's worktree is the wrong place to judge the PR. Keep a small [detached worktree](glossary.md#detached-worktree) of the default branch for the gate and run `.claude/ci-green.sh` and `.claude/gate.sh` from there. Waiting with `ci-green.sh` from the PR's worktree is fine for convenience, but the gate call that decides the merge runs from the default branch's copy. This is the one place the recipe lives: the handoff template and the header of `gate.sh` point here.

```bash
git fetch origin
git worktree add --detach <folder> origin/<default branch>   # once
git -C <folder> fetch origin                                 # before each use
git -C <folder> checkout --detach origin/<default branch>
cd <folder> && .claude/gate.sh <pr> <sha the reviewer saw>
```

**The first PR of a repo.** The default branch has no `.claude/gate.sh` yet, so the worktree has nothing to run. Until the kit is merged, run the kit's own copy from inside any worktree of the repo: `bash <scaffold folder>/template-run/.claude/gate.sh <pr> <sha>`, and the same for `ci-green.sh`. The repo's `gate.conf` is not read then (it is read from next to the script), so export `CI_CHECK` and `CI_APPROVAL_LABEL` yourself. Review the workflow files of that PR by hand: nothing independent judges them. After the merge, make the gate worktree as above.

**`gh` needs the repo.** `gate.sh` calls `gh pr view <pr>`, which finds the repository from the git remote of the folder you run it in. The gate worktree has to belong to your clone (`git worktree add` shares its remotes), or be a clone itself, and `gh` has to be logged in. Check once with `cd <folder> && gh pr view <pr> --json number`. With several remotes, run `gh repo set-default` there. Without a repo context `gate.sh` stops with exit 2 and "gh could not read PR".

### The PR text check

**`pr-text-check.sh <pr>`** reads the title and the description of a PR and exits 1, with one line per finding, on:

- pasted tool output: a line that starts with a lower-case `hint: ` (`gh` and `git` print these), or with `remote: ` and then what `git push` prints (Create a pull request, Resolving deltas, Counting, Compressing, Enumerating, Writing, Total, To create, a URL, `error:`, `fatal:`, `warning:`, or nothing). It is flagged also inside a code block or after `> `, because that is pasted output. These two take no list or emphasis markers and are case sensitive, so `Hint: run it`, `**Hint:** run it` and `- Remote: origin is renamed` are prose and pass, and so does a mention in the middle of a sentence. The continuation lines of gh's wait hint (the indented `gh event listen` line and the list under it) are not flagged on their own: the first line comes with them;
- a Claude sign-off: a `Co-Authored-By` trailer with a Claude name and an anthropic.com address, or with the `noreply@anthropic.com` address alone (a person called Claude Monet passes); a line that starts with "Generated with" or "Generated by" and then Claude or Claude Code; a `Claude-Session` line; or a link to a real session (`claude.ai/code/session_...`, `claude.ai/chat/<uuid>`, `claude.ai/share/<uuid>`). The plain words "claude.ai connector" and a docs URL such as `claude.ai/docs/sessions-and-projects` pass;
- an empty description.

**A finding is a line that is the thing, not a sentence that mentions it.** The line may start with list, quote or emphasis markers (`-`, `*`, `>`, `_`, `#`), spaces and an emoji, then the words. A sentence that quotes a phrase, or a phrase in backticks, passes, so a PR that documents this check does not fail it. The session links are the exception: they count anywhere in a line. What it lets through on purpose: a numbered line (`1. Generated with Claude Code`), a link around the whole phrase, and a Claude trailer with a GitHub noreply address. When it fails, it says how to mention such a text on purpose: in the middle of a sentence or in backticks.

Exit codes: 0 clean, 1 a finding, 2 usage, a missing tool or a `gh` error. The coordinator runs it before the merge, in the merge line above. If it fails, fix the text with `gh pr edit <pr> --body-file <file>` and run it again.

**`gate.sh` does not call it.** The gate answers one question, is CI green on this head, and its verdict line and exit codes stay as they are. The text check is a separate step, because a PR can be green and still carry a pasted hint.

**Why the JSON goes through a file.** `gh` prints its hints on stderr. A shell wrapper or an agent tool that merges stderr into stdout puts the hint in front of the JSON, and the parse fails: that happened with `gh pr view --json` in another project. So the script writes the answer of `gh pr view --json title,body` to a file, stderr to another, and reads the JSON from the first `{` on. Do the same in your own scripts: `gh pr view 12 --json title,body > pr.json 2> pr.err`, or `--jq` into a file, and parse the file.

**Without a network.** `pr-text-check.sh --file <path> [--title <text>]` checks a text you give it, `--file -` reads stdin. The tests use this.

## Protect the default branch in GitHub

Nothing in the kit stops a push to the default branch or a merge on red CI. **`gate.sh` is a check the coordinator runs, not a lock.** A token that can merge can merge without it, and an agent that runs with your token has that token. The lock is a rule in GitHub, on the branch. The kit does not set it for you: no script of the kit changes a repo setting. You run the commands below once per repo, and read them back.

**The plan decides.** Rulesets and branch protection are free on public repos. On a private repo they need GitHub Pro, Team or Enterprise, see [about rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) and [about protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches). On a private repo with the Free plan the API refuses and tells you to upgrade to GitHub Pro or make the repository public. Then only the merge settings further down are available, and the gate is the only check you have. Say so in the handoff, so nobody takes it for a lock.

### Step 1: a summary job that has run once

**The check has to exist before you require it.** A required check that no run ever reported makes every merge wait for it. So first add one job that always runs and fails on every result of a job it needs except success or skipped (so on failed and cancelled too), and it passes when every job it needs was skipped. Merge that, and let it run once. This is the minimal job, to put under `jobs:` in your workflow, with your own job names in `needs`:

```yaml
  all-checks:
    needs: [test, lint]
    if: always()
    runs-on: ubuntu-latest
    steps:
      - env:
          RESULTS: ${{ join(needs.*.result, ' ') }}
        run: |
          [ -n "$RESULTS" ] || { echo "no results: is needs filled in?"; exit 1; }
          for r in $RESULTS; do
            case "$r" in success|skipped) ;; *) echo "a needed job: $r"; exit 1 ;; esac
          done
```

`if: always()` makes it run when a needed job failed, so it can report that. A needed job that was skipped does not fail it, which is what you want for a job that a path filter leaves out. **List every job in `needs`, also the ones other jobs wait for.** When a job fails, the jobs that need it are skipped, and a skipped job passes here: with only the last job in the list, the failure before it would not count. The workflow has to run on `pull_request`, or a PR never gets the check. The job name, here `all-checks`, is the name of the check. Read the exact name once it has run: `gh pr checks <pr>` lists the checks of a PR, and the name is the first column. It is the name you put in `CI_CHECK` and in the ruleset.

### Step 2: the ruleset

What it says, rule by rule:

- **A pull request is required, with 0 approvals.** Nobody pushes to `main`. A solo owner cannot approve their own PR, so a required approval would block every merge. The gate stands in, with a fresh reviewer wherever [one is due](#which-pull-requests-get-a-review). With a team, see [approval label and required reviews](#approval-label-and-required-reviews).
- **Squash only.** One commit per PR on `main`, and the CHANGELOG line can name it.
- **One required check, with the branch up to date.** The name is the same as `CI_CHECK`, see below.
- **No force push and no deletion** of the branch.
- **No bypass for anyone.** If you can bypass the rules, so can an agent that runs with your token. The empty list `bypass_actors` means admins are bound too.

**A pull request can change its own checks.** On a `pull_request` event GitHub runs the workflow file from the pull request, not from the default branch. A PR that edits the workflow, or a script the workflow calls, changes the check that judges it: it can make the summary job pass without running the tests. The required check and `gate.sh` read the result and cannot see this. So a change under `.github/` needs a look by a person or a reviewer before the merge, whatever the gate says. With a team, CODEOWNERS on `.github/` plus a required review from the code owner turns that into a rule. Do not move a workflow to `pull_request_target` to get around it: that runs the base copy with write access to the repo and fork code in reach.

Save this as `ruleset.json`. Replace one thing: `all-checks`, the name of your summary check from step 1. `15368` is the app id of GitHub Actions, so only a check from Actions counts. If the check comes from another CI, leave the `integration_id` key out.

```json
{
  "name": "main",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "bypass_actors": [],
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": false,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_review_thread_resolution": false,
        "allowed_merge_methods": ["squash"]
      }
    },
    {
      "type": "required_status_checks",
      "parameters": {
        "strict_required_status_checks_policy": true,
        "do_not_enforce_on_create": false,
        "required_status_checks": [{ "context": "all-checks", "integration_id": 15368 }]
      }
    }
  ]
}
```

Create it, with your own `OWNER/REPO`. You need admin rights on the repo:

```bash
gh api repos/OWNER/REPO/rulesets --method POST --input ruleset.json
```

Read back what is in force on the branch, from the rules side:

```bash
gh api repos/OWNER/REPO/rules/branches/main > rules.json
```

The file lists one entry per rule: `deletion`, `non_fast_forward`, `pull_request` and `required_status_checks`, each with its parameters. A rule that is missing from it is not enforced. `gh api repos/OWNER/REPO/rulesets` lists the rulesets of the repo, and `gh api repos/OWNER/REPO/rulesets/<id>` shows one, with `current_user_can_bypass`: it should say `never`. To change a rule, send the whole file again with `--method PUT` to the second URL.

### Step 3: the merge settings

These are on every plan:

```bash
gh api repos/OWNER/REPO --method PATCH \
  -F allow_squash_merge=true -F allow_merge_commit=false -F allow_rebase_merge=false \
  -F delete_branch_on_merge=true
gh api repos/OWNER/REPO > repo.json
```

Read `allow_squash_merge`, `allow_merge_commit`, `allow_rebase_merge` and `delete_branch_on_merge` in `repo.json`. Old merged branches stay: delete each one only after you checked that its PR is merged.

### Undo

Find the id of the ruleset and switch it off. To switch it on again, send `active` in the same way:

```bash
gh api repos/OWNER/REPO/rulesets > rulesets.json
echo '{"enforcement": "disabled"}' > off.json
gh api repos/OWNER/REPO/rulesets/ID --method PUT --input off.json
```

Or delete it for good. The branch then has no lock at all:

```bash
gh api repos/OWNER/REPO/rulesets/ID --method DELETE
```

`ID` is the `id` of the ruleset in `rulesets.json`. GitHub's [update a repository ruleset](https://docs.github.com/en/rest/repos/rules#update-a-repository-ruleset) lists every body field as optional, so a body with only `enforcement` is a valid update. You can do the same in the web page: Settings, Rules, Rulesets. The merge settings from before are a separate thing: change them back with the same `PATCH`. Switch it off first when you only want to merge something past it once, then switch it on again.

**You can always change the ruleset itself.** An empty `bypass_actors` is about merging and pushing past the rules. It does not stop a person with admin rights on the repo from editing or deleting the ruleset. The same is true for a token with admin rights, so do not hand that token to an agent.

### What to know before you switch it on

**Up to date means more CI runs.** With the branch required to be up to date, every merge makes each other open PR out of date: it has to be updated and CI runs again before it can merge. That costs a CI run per open PR per merge. It also catches two changes that are each fine and break when they meet, which is why it is on here. Leave it off (`strict_required_status_checks_policy`: `false`) when CI is slow or costs money, many PRs are open at once, or you run parallel builders on separate areas. The risk is then yours, and the first red run on the default branch is how you find out. GitHub says the same, see [required status checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches).

**Require one summary job, not the matrix jobs.** A workflow that a path filter or a branch filter skips reports no check at all, so a required check from it stays pending and blocks the merge, see [troubleshooting required status checks](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks). A [summary check](glossary.md#summary-check) that always runs, `if: always()`, and fails when a job it needs failed, does not have that problem. Do not require a matrix job: its name changes when you add or change a version, and the old name then never reports.

**Name the same check twice.** Put the summary job's name in `CI_CHECK` and in `required_status_checks`. Then the gate and GitHub judge the same thing: the gate tells the coordinator early, the ruleset refuses the merge. If the names differ, the gate can say GREEN where GitHub blocks, or the other way round.

**Merged branches are deleted.** With `delete_branch_on_merge` on, GitHub deletes the head branch of a PR when it is merged. A PR that was stacked on that branch gets its base changed by GitHub to the default branch, so a stack survives the merge of its bottom PR. After a squash merge the stacked branch still holds the old commits of the bottom PR, so merge the default branch into it before you merge it, or its diff shows them again.

### Approval label and required reviews

`CI_APPROVAL_LABEL` and a required review do different jobs. The label is read by the gate, set by a person or by the coordinator with the same `gh` login, so it is a signal and not a lock. A required review is a rule of GitHub: the merge button stays off until someone other than the author approves. The gate does not read reviews.

With one human, keep `required_approving_review_count` at 0 and use the label if you want an explicit "the owner is satisfied". With a team, set the count to 1 or more, and add `"require_last_push_approval": true` if an approval must not survive a new push. Let people approve in GitHub, and keep the label only when the owner wants a second, explicit step after the review. The gate still checks the label when you set it, so the two do not replace each other. Agents never approve: a review that an agent left with your token is yours.

## Budget

The handoff file has a Budget section: a limit in a unit the coordinator can count (PRs merged, review rounds, hours of wall-clock time), a point to pause and report, and a point to start no new work. The coordinator writes the start in the progress log, and the running count when git and GitHub cannot give it. It cannot read `/usage` or the status line: they are displays for you, and a session has no tool that returns its own cost. For a dollar stop, you give the figure at each milestone, and without one the run goes on by the count. With ccusage installed, the kit's status line caches the spend of the machine for the day in `~/.claude/.cache/statusline-cost.json` (`today`, in dollars). The coordinator can read that file, but it counts every session on the machine, so it writes the figure at the start and stops on the difference. Size the limit for the work: one that is too small makes Claude stop early.

## The CI scripts, rule by rule

Every rule of `gate.sh` and `ci-green.sh` in one place: the short version is in [the CI scripts](#the-ci-scripts) above, the settings are in the [reference](reference.md#ci_check-and-ci_approval_label).

**Arguments.**

- The PR has to be a number. The expected SHA has to be at least 7 characters (`ci-green.sh`: 7 to 40 hex characters). Anything else is refused with exit 2 before `gh` is called, so an unset variable cannot skip the head check. `--help` prints the usage and exits 0.
- Both scripts judge CI only. Whether the PR is mergeable (conflicts, behind, blocked) is printed in `merge`, not judged. Both exit 0 only on green.

**Exit codes.**

| Exit | `gate.sh` | `ci-green.sh` |
|---|---|---|
| 0 | Green | Green on that head |
| 1 | Red, closed, merged, another head or not approved | Red, closed, the head moved, or the expected head never showed within the grace period |
| 2 | Usage error, missing tool, `gh` error, or a `gate.conf` that is bad or cannot be read | The same, and a `CI_CHECK` that still does not exist after the grace period |
| 3 | Pending, no checks yet, or `CHECK_NOT_FOUND` | Still not finished after the time limit |

**Waiting** (`ci-green.sh`):

- It asks `gate.sh --ci-only` every `CI_GREEN_INTERVAL` seconds (default 30), at most `CI_GREEN_MAX_TRIES` times (default 240, two hours), then prints `RESULT <pr> TIMEOUT` and exits 3. A value of either that is not a number falls back to its default.
- A call to `gh` that fails gets five tries in a row, the first call included. After the fifth it prints `RESULT <pr> GH_FAILED` and exits 2. A network hiccup is covered, and a wrong PR number or a missing login takes five intervals to show up.
- Given an expected SHA, a PR that still shows another head is waited for, up to `CI_GREEN_GRACE` seconds, then it ends as `HEAD_MOVED` (exit 1): a typo or a force-push never shows up. Once the PR has shown the expected head, a later change of head is final at once.
- Without an expected SHA, the first answer decides which head counts, and GitHub can still show the previous head for a moment.
- Right after a push `gate.sh` can answer `CHECK_NOT_FOUND` while CI is still starting (another workflow has registered, the one named in `CI_CHECK` has not). `ci-green.sh` waits through that for the grace time.

**Which checks count.**

- With `CI_CHECK` only that check counts and it has to be `SUCCESS`. Without it every check counts: skipped and neutral are fine, but at least one has to succeed.
- One source: the gate asks GitHub one paged GraphQL question (`gh api graphql`, 100 checks a page, 50 pages at most, every page for the same head) and reads the state, the head, the merge state, the labels and every check from that one answer. Per check that is the type (check run or commit status), name, status, result, start and end time, the app, and the workflow run with its event and workflow id. The host, owner and repo come from the PR's own url (`gh pr view --json url`), and every `gh api` call gets `--hostname`, so with logins for github.com and an Enterprise host the question and the repo name go to the right server only. Nothing is read from the url of a check. A call that fails, an answer with errors, an answer that does not fit or a head that changes between pages stops the gate with exit 2. It never reads a check as green then.
- An older entry is dropped only when a newer one is the same thing and the older one was over before the newer one started. The same thing is the same type, name, app, workflow (by its id, so two workflow files with one name stay apart) and event. So a job that a new run of the same event ran again, a run that came again after a close and reopen or a label event, or a cancelled run is replaced by the newer one. A workflow that runs for two events (`on: [push, pull_request]`) is two runs on one head, they test different trees, and both count: a failure in one of them is red even when the other passed later.
- Everything else stays, so a failure stays visible. A newer entry that is `SKIPPED` or `NEUTRAL` replaces nothing: a label event can skip a workflow whose earlier run failed. A check run without a workflow run (an app, a test reporter) is the same thing only as another one without a workflow run from the same app, and a commit status only as another status of that name, never across the two types. An entry without usable times (none, the year 0001, or finished without a completion time) is never dropped, the same second is not "before", and two jobs of one run with the same name both count, overlapping or not (the answer holds only the newest attempt of a job in a run, so a second entry with the name is a second job, as in a reusable workflow, and job names do not have to be unique). When it is unclear whether two entries are the same thing, both count and the worst result wins.
- Where the gate and `gh pr checks` differ, the gate is the stricter one. A `CANCELLED` check is red here, and `gh pr checks` does not count it as a failure.
- The JSON names the repository it judged (`repo`, from the url of the PR). With `GH_REPO` set, `gh` reads the PR with that number in that other repository, whatever the checkout is, so the gate says on stderr that `GH_REPO` is set. Check `repo` before you merge.
- A PR can add a job with the name in `CI_CHECK` itself, so review changes to workflows.
- Without `CI_CHECK`, a workflow that has not registered its checks yet is invisible to the gate, so set `CI_CHECK` to a summary check: it registers last and only goes green when the jobs it needs have.

**`--ci-only`** is the internal form that `ci-green.sh` uses. It skips the approval label, also one from `gate.conf`, and answers "is CI green", never "may this merge". When it skips a label that was set, on a green PR, it prints a warning on stderr and puts `"approval":"skipped"` in the JSON line, so a merge script can refuse that. Nothing in the environment switches the label off: a stray `GATE_NO_APPROVAL` has no effect.

**The approval label** is looked at for a green PR only. The JSON gets an `approval` object: `label`, `state` (`approved`, `missing`, `stale` or `unknown`), `labeled_at`, `pushed_at` and `labeled_by`.

- Two more `gh` calls: the issue events of the PR give when the label was last added, the repository's push feed (`gh api repos/<owner>/<repo>/activity`, on the host of the PR) gives when this head was pushed, both on GitHub's clock. The label has to be strictly later, in whole seconds, or the state is `stale`. Commit dates are not used: they are set on the author's machine and say nothing about when a push landed.
- Together the two checks close the gap between push and merge: the label has to be newer than the push, and the expected SHA has to be the head that was reviewed, so a push after the review or after the label cannot slip through.
- When the gate cannot tell it fails closed with `unknown`: a failed call, a PR from a fork (its pushes are not in this repository's feed), no push of this head among the newest 100 of the branch, a time that does not parse, or a label that is not among the first 100 labels of a PR that has more than 100.
- Anyone who may label the PR can add the label, so GitHub's permissions still decide who the owner is.

**SonarCloud.** With `SONAR_PROJECT` and `SONAR_TOKEN` set, `gate.sh` prints a second line, `sonar: <status>`, for information only: it never changes the verdict or the exit code. It prints `sonar: unknown` when the answer cannot be read, and also without calling `curl` when the token contains a double quote, a backslash or a newline, or the project name has anything but letters, digits, dot, underscore, colon and hyphen. `ci-green.sh` does not call Sonar.

**Read the verdict, not only the exit code.** Exit 0 means green, but a merge script has to read `verdict` (and `head`) from the JSON line too: it is the line that says what was judged. A caller that only looks at the exit code, or that throws the line away, cannot tell `GREEN` from a gate that was never asked about the rules it believes are in force. `ci_check` and `ci_approval_label` in the line are the rules that were in force (`null` when unset; `ci_approval_label` is `null` under `--ci-only`): a script that expects a check or a label compares them.

**Which `gate.conf` was read.** `gate.sh` reads `gate.conf` from the folder the script really lives in: a symlink to the script is followed, and a `CDPATH` or the folder you stand in changes nothing. The JSON line says which file it was in `gate_conf` (`null` when there is none), and with no file the gate prints one line on stderr, so a missing file is never silent. A `gate.conf` that exists but cannot be read (no permission, a broken symlink, a folder) is an error, exit 2, never a skip. A script that does not run as a file (`bash < gate.sh`) is refused for the same reason. A `gate.conf` with old Mac line endings (a carriage return and no line feed) is an error too, exit 2: read as one line it would drop every rule. If `.claude/gate.sh` is a symlink to a shared copy and the repo has its own `gate.conf` next to the link, the one in the shared folder would be read and yours would not: the gate stops with exit 2 and names both. Copy the scripts into the repo instead of linking them, or keep one `gate.conf` (a link to the same file is fine). `ci-green.sh` does the same check.

**Where to run the gate.** From a detached worktree of the default branch, not from the PR's branch: `gate.sh` and `gate.conf` are read from the checkout the script runs in, and a PR that changes either would be judged by its own version. The commands are in [the gate worktree](#the-gate-worktree).
