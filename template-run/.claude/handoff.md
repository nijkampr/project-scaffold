# Handoff: <topic>

<!-- Copy this file to .claude/handoff-<topic>.md and the ledger (PROGRESS.md) to .claude/PROGRESS-<topic>.md, or keep the plain names for a single run. Delete this comment after filling in. -->

Coordinator = your main Claude Code session. Worktree = a second checkout of the repo made with `git worktree add`, so builders do not collide.

Kickoff: `Read <repo>/.claude/handoff-<topic>.md and execute it. Start now.`

Ledger: `.claude/PROGRESS-<topic>.md`. Read it first, it is the source of truth.

## Goal

<What should be true when this run ends, and why it matters.>

## Done when

- <Acceptance criterion per item, checkable.>
- Every PR green on its head SHA, reviewed once on the finished change (again only after a fix for something that blocked), <merged by whom>.

## Budget

<cap> hard cap. Park at <n>, stop new work at <n>. Take the baseline at the start.

## Roles

- Coordinator: plans, runs `.claude/ci-green.sh <pr>` in the background, runs `.claude/gate.sh <pr> <head-sha>`, merges if allowed, keeps the ledger and posts every update on the tickets.
- Builders (`implementer`): one ticket each, own worktree, follow `.claude/builder-rules.md`, stop at "pushed, PR open".
- Reviewer (`reviewer`): once per PR, after the gate is green. If it finds something that blocks, the builder fixes it and a new reviewer looks at the new head: one that already said "fix needed" looks for its own points and misses the rest.
- Reading and lookups: `scout` or `analyst` when the material is big and only the conclusion matters.

## Merge

Who may merge: <owner only, or the coordinator when the review passed>. Before merging, run `.claude/gate.sh <pr> <sha the reviewer saw>`: it fails when CI is not green or the PR has moved since the review. If the repo has one summary check that decides, set `CI_CHECK` to its name (see the top of `gate.sh`).

## Open work

1. <ticket: one line>

## Lessons from earlier runs

- <only the ones that changed behaviour>
