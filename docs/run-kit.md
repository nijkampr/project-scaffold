# The run kit: long builds with many PRs

The run kit is for work that takes many pull requests and several builders at once. For everything smaller, use the [daily flow](daily-use.md) and skip this page.

Back to the [README](../README.md). Add it to a repo with `new-project.sh --run`, see [install](install.md#add-the-kit-to-a-repository).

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

> Write a handoff for <goal> from .claude/handoff.md. Read CLAUDE.md and the ADRs and docs that bind this work first, and list them in the handoff. Create the progress log for this run. Ask me what is unclear, then stop.

Claude reads the template and the repo, writes `.claude/handoff-<topic>.md`, creates the progress log named on its `Ledger:` line (for example `.claude/PROGRESS-<topic>.md`, from `.claude/PROGRESS.md`) and asks you what it could not work out: the goal's edges, the budget, who may merge. Answer, read the handoff, fix what is wrong.

Then start a **fresh session** and say:

> Read .claude/handoff-<topic>.md and execute it.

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
- **Builders** (`implementer`): one ticket each, in its own **worktree**, following `builder-rules.md`. They stop at "pushed, PR open, local checks green" and report to the coordinator: PR number, head SHA, test result, anything unfinished. They do not edit the progress log (a question for you goes to the coordinator, who writes it there), wait for CI, merge or post on tickets.
- **Reviewer** (`reviewer`): once per PR, on the finished change, fresh every round. When it starts is set by the `Review starts` line in the handoff: in parallel with CI (the default) or after CI is green. It runs the code in a scratch copy from the first round (see [daily use](daily-use.md#one-review-at-the-end)) and marks each verdict `executed` or `read only`.
- **Readers** (`scout`, `analyst`): when the material is big and only the conclusion matters.

A worktree is a second checkout of the repo in another folder (`git worktree add`). Builders each get one, so they do not overwrite each other. `builder-rules.md` puts them outside the repo, for example `../wt-<ticket>`.

**The progress log.** From the moment the run starts, the coordinator keeps the log by itself: item, status, PR, head SHA, CI result, merge SHA, decisions, what is blocked on you. Builders report to the coordinator and never edit it. Their worktree has its own copy, so an edit there would land in their PR and collide with the other builders.

## The loop

1. The coordinator gives a ticket to an `implementer` with the worktree path and the handoff file.
2. The builder works tests first, pushes, opens the PR and reports the PR number and head SHA.
3. The coordinator starts `.claude/ci-green.sh <pr>` in the background and carries on with something else.
4. The coordinator starts one fresh `reviewer` with the diff, the ticket and one to three personas. By default that happens at once, in parallel with CI. If the handoff says "after CI is green", it waits for `ci-green.sh` to report green on that head.
5. If the reviewer finds something that blocks, or CI goes red, the builder fixes it, pushes, and CI runs again on the new head. A **new** reviewer looks at the new head. After two review rounds in a row that end in "fix needed", the coordinator hands the next fix to a fresh builder, briefed from the progress log and the review findings, because the first builder's context is large by then.
6. Before the merge the coordinator runs `gate.sh <pr> <sha the reviewer saw>`. It fails when CI is not green or the PR moved since the review. Run it from the gate worktree (below), not from the PR's branch.
7. Read the PR text with `.claude/pr-text-check.sh <pr>`: it fails on pasted tool output, a Claude sign-off or an empty description, see [the PR text check](#the-pr-text-check).
8. Merge:

```bash
.claude/gate.sh <pr> <sha the reviewer saw> && .claude/pr-text-check.sh <pr> && gh pr merge <pr> --squash --match-head-commit <sha the reviewer saw>
```

**A review that runs the change takes longer.** Plan for it: a round with several mutation runs can take half an hour or more. Every test run of a reviewer has a time limit, and it stops what it started before it reports.

**If you limit the reviewer.** If you tell a reviewer not to run things (the test suite, say, because something else is using the machine), it says so at the top of its verdict and marks the lenses it could not run `read only`. A pass like that means less. The coordinator makes up for it: a later round, before the merge, where a reviewer runs the change in a scratch copy.

**Review in parallel or after CI.** Parallel saves the CI wait on every round. It costs one wasted review when CI goes red, because the fix is a new head and needs a new reviewer. After CI is green fits fast CI, or changes that often fail in CI. It is a choice per project, written in the handoff (the coordinator acts on it, `gate.sh` does not). Claude asks for the usual CI time when it writes the handoff. The merge rule is the same either way: CI green and the review passed on the same SHA, checked by `gate.sh` and merged with `--match-head-commit`.

`--match-head-commit` makes GitHub refuse the merge if a new commit arrived after the check, so the guard holds even in the seconds between the two commands. The handoff says who may merge: you only, or the coordinator once the review passed.

<p align="center">
  <img src="assets/run-kit-review.svg" width="940" alt="Builder, reviewer, CI and gate on one pull request. You tell the coordinator to read the handoff and execute it. The coordinator gives the implementer a ticket, a worktree and the builder rules. The implementer pushes, opens the PR and returns the PR number and head SHA. The coordinator runs ci-green.sh in the background and CI answers RESULT GREEN on that head. A fresh reviewer gets the diff and the personas and returns a verdict per persona. If a finding blocks, the implementer fixes it and pushes, CI runs again and a new reviewer looks. Then the coordinator runs gate.sh with the PR and the SHA, CI answers exit 0 on the same head, and the coordinator hands the merge to you or merges itself if allowed.">
</p>

## The CI scripts

Builders and reviewers never poll CI: every poll re-reads their whole context. Only the coordinator waits.

**`gate.sh <pr> [expected-head-sha]`** looks once and prints one line of JSON: `verdict`, `head`, `merge` (merge state, printed not judged) and `not_green` (the checks that are not). Pass the SHA the reviewer saw and it fails when the PR has moved. Give at least 7 characters. The PR has to be a number: anything else (a typo, a URL, a flag) stops with exit 2 and the usage line, before `gh` is called, except `--help`, which prints the usage and exits 0. `ci-green.sh` does the same.

**`gate.sh --ci-only <pr> [expected-head-sha]`** is the internal form that `ci-green.sh` uses. The gate skips the approval label and answers "is CI green", never "may this merge". The merge call is `gate.sh` without it. When it skips a label that was set, on a green PR, it prints a warning on stderr and puts `"approval":"skipped"` in the JSON line. Nothing in the environment can do this: a stray `GATE_NO_APPROVAL` has no effect.

**`ci-green.sh <pr> [expected-head-sha]`** waits. It asks `gate.sh` every 30 seconds, for two hours at most, until CI is finished on the head SHA it started with, and prints `RESULT <pr> <verdict> <gate output>`. Exit 0 means CI is green on that head. It does not mean the PR is approved: the merge goes through `gate.sh`. Start it in the background: `.claude/ci-green.sh 12 abc1234 > ci-12.log 2>&1 &`. Right after a push, pass the SHA you pushed (7 characters or more): GitHub can still show the previous head for a moment, and without the SHA the script would report on that one. With it, a PR that shows another head is waited for, not failed, up to the normal limit. Once the PR has shown the expected head, a later change of head ends the run as `HEAD_MOVED`. `CI_GREEN_INTERVAL` (seconds) and `CI_GREEN_MAX_TRIES` override the defaults. A wrong PR number or a missing login stops it at once, a network hiccup later gets five tries.

| Exit | `gate.sh` | `ci-green.sh` |
|---|---|---|
| 0 | Green | Green |
| 1 | Red, closed, merged, another head or not approved | Red, closed, the head moved, or the expected head never showed up within the grace period |
| 2 | Usage error, missing tool, gh error or a bad `gate.conf` | The same, a malformed expected sha, or a `CI_CHECK` that does not exist after the grace period |
| 3 | Pending, no checks yet, or `CHECK_NOT_FOUND` | Still not finished after the limit |

**`CI_CHECK`.** If your repo has one required summary check, set `CI_CHECK` to its name, for example `export CI_CHECK=all-checks`. Then only that check counts, and it has to be `SUCCESS`. Without it every check counts: skipped and neutral are fine, but at least one has to succeed. A workflow that has not registered its checks yet is invisible then, so a summary check is the safer choice. A PR can add a job with that name itself, so review changes to workflows.

**Right after a push**, `gate.sh` can say `CHECK_NOT_FOUND` while CI is still starting: the checks have not all registered yet. `ci-green.sh` waits through that, see below.

**A misspelled `CI_CHECK`** (`ci_ok` for `ci-ok`) used to look like "no checks yet" and wait for 2 hours. When the head has checks and none has that name, `gate.sh` now says `CHECK_NOT_FOUND` (exit 3) and lists the names that exist under `checks_found`. `ci-green.sh` waits for the grace period, in case the check registers late, then prints `RESULT <pr> CHECK_NOT_FOUND` and exits 2. The grace is `CI_GREEN_GRACE` seconds, 300 by default. With no checks at all the verdict stays `NO_CHECKS` and it keeps waiting.

**A summary check appears last.** A summary job such as `ci-ok` only registers after the jobs it depends on, and those can take longer than 300 seconds. So `ci-green.sh` does not run the grace clock while any other check on the head is still pending: it keeps waiting, up to the normal limit of two hours, and starts counting the grace only once nothing is pending. If the named check still does not exist by then, it is a misspelling and the result is `CHECK_NOT_FOUND`.

**The expected sha.** `ci-green.sh 12 abc1234` refuses a sha that is not 7 to 40 hex characters at once (exit 2). A well-formed sha that the PR never shows, such as a typo or a head replaced by a force-push, is waited for during the same grace period (a push may not have landed yet). Then it prints `RESULT <pr> HEAD_MOVED` with the head it sees and exits 1. Once the PR has shown the expected head, a later change of head is final at once.

**`.claude/gate.conf`.** Per-repo defaults so a forgotten `export` does not leave the gate open. One `CI_CHECK=name` or `CI_APPROVAL_LABEL=name` per line, `#` comments and blank lines. It sits next to `gate.sh`, is parsed as text and never run, and `ci-green.sh` reads it through `gate.sh`. A variable set in the environment wins over the file, but a set and empty `CI_CHECK` or `CI_APPROVAL_LABEL` exits 2 with a message, so a typo cannot make every check count or switch the label off. An unknown key or a line that does not parse stops the gate with exit 2. **Run the gate from a copy of the default branch, not from the PR's branch:** the file is read from the checkout the script runs in, so a PR that changes `gate.sh` or `gate.conf` would be judged by its own version. See [the gate worktree](#the-gate-worktree) and [reference](reference.md#ci_check-and-ci_approval_label).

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

**`CI_APPROVAL_LABEL`.** The handoff file says who may merge. To have the gate enforce it, export `CI_APPROVAL_LABEL` (for example `approved`) and decide who sets the label: the owner when satisfied, or the coordinator sets it after the review passed on the current head, if the owner says so. Builders and reviewers never add or remove the approval label: they use the same `gh` login as the coordinator, so the gate cannot tell who set it. A PR with green CI but without the label then gets the verdict `NOT_APPROVED` and exit 1, and the JSON carries an `approval` object: `label`, `state`, `labeled_at` and `pushed_at`. `ci-green.sh` ignores the variable, since it only waits for CI. It does that by calling `gate.sh --ci-only <pr> [sha]`. With `--ci-only` the gate skips the label and answers "is CI green", never "may this merge": the merge call is `gate.sh` without it. When it skips a label that was set, on a green PR, it prints a warning on stderr and puts `"approval":"skipped"` in the JSON line, so a merge script can refuse that. The environment cannot switch the label off: a stray `GATE_NO_APPROVAL` has no effect.

**A label from before the last push does not count.** For a green PR the gate makes two more `gh` calls. The issue events of the PR give the time the label was last added. The repository's push feed (`gh api repos/{owner}/{repo}/activity`) gives the time the current head was pushed, on the same GitHub clock. The label has to be strictly later, in whole seconds, or the state is `stale`. Commit dates are not used: they are set on the author's machine and say nothing about when a push landed. When the gate cannot tell, it fails closed with the state `unknown`: a failed call, a PR from a fork (its pushes are not in this repository's feed), no push of this head among the newest 100 pushes of the branch, or a time that does not parse. Anyone who may label the PR can add the label, so GitHub's permissions still decide who the owner is. After a new push a label that is already on the PR stays stale: adding it again makes no new label event. Take it off and put it on again with `gh pr edit <pr> --remove-label <label>`, then `gh pr edit <pr> --add-label <label>`. Pass the expected head sha as before: the label check and the sha check together close the gap between a push and the merge.

**Without `CI_CHECK` a builder can turn the gate green by removing the failing job.** A skipped check counts as fine, and a check that the PR deleted from the workflow is not there to fail. For every run in which agents open the PRs, set `CI_CHECK` to a summary job that always runs and depends on the others. A check that was run more than once (a failed job that was re-run) can show up twice in the rollup, so `gate.sh` counts only the newest run of each name and workflow.

Both scripts exit 0 only on green. They look at CI only: whether the PR is mergeable (conflicts, behind, blocked) is printed, not judged. If `SONAR_PROJECT` and `SONAR_TOKEN` are set, `gate.sh` adds a SonarCloud status line for information.

Test them with `bash tests/run-tests.sh`. It runs both against a fake gh, no network, and every gate run has a time limit, so a broken script fails a case instead of hanging the suite. To check Linux from a Mac, run `bash tests/run-linux.sh`: it needs podman or docker and runs the suite on Ubuntu 22.04 (jq 1.6) and 24.04 (jq 1.7).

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
