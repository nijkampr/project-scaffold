# Builder rules: <repo>

`<base>` = the branch PRs target (for example `main`). Worktrees go in a folder outside the repo, e.g. `../wt-<ticket>`.

Repo: `<repo>` = your checkout (the main checkout stays on <base>; touch it only for `git worktree add`).

## Setup
- `git -C <repo> fetch -q origin && git -C <repo> worktree add --no-track ../wt-<ticket> -b <prefix>/<ticket>-<slug> origin/<base>`
- Read `CLAUDE.md` and the ticket first: the ticket's acceptance criteria are the bar. Check git log and the code, it may be partly done.
- The coordinator posts the updates on the ticket. Builders report to the coordinator.

## Build
- Tests first. Negative paths and boundaries. No test that cannot fail.
- Same PR: affected docs, and the CHANGELOG under `## [Unreleased]` if the repo keeps one.
- Builders and reviewers never add or remove the approval label (`CI_APPROVAL_LABEL`) on a PR. They use the same `gh` login as the coordinator, so the gate cannot tell who set it.
- Stage explicit files only. Commit `<type>: <what and why>`, no attribution trailer (change this if your team wants one).

## Before push
- <lint command> on changed files, <test command> green.

## PR
- `gh pr create --base <base> --body-file <file>`, body in the order the `implementer` agent defines (problem, what changed, how it was tested, notes for the reviewer), using the repo's PR template if it has one.
- The body is text you wrote: no pasted command output in a PR body, an issue or a commit message (`gh` prints `hint:` lines, `git push` prints `remote:` lines). After `gh pr create`, keep only the URL line.
- Write `gh ... --json` output to a file, stderr to another, and parse the file: a hint line can land in front of the JSON.

## Stop line
- Stop at "pushed, PR open, local checks green". Report: PR number, head SHA, test result, anything unfinished.
- After two review rounds in a row that end in "fix needed", the coordinator hands the next fix to a fresh builder, briefed from the progress log and the review findings, because the first builder's context is large by then. If that is you, start from those two, not from the earlier builder's history.
- The coordinator decides when the review starts (the Review starts line in the handoff), and a fix after a review or a red CI is a new head: push it and report the new SHA.
- The coordinator waits for CI and merges, so don't poll, merge or use `--admin`. Stop the processes you started, and only those, by PID.
- A product question, an ADR conflict or an action that cannot be undone: report it to the coordinator and stop. `CLAUDE.md` may say to write it in the progress log: that is for the main session, so leave the log alone.
- Return conclusions and file:line pointers, not file dumps.
