# Handoff: <topic>

<!-- Claude writes this file; you do not fill it in by hand. Ask for it in the main session:
     Write a handoff for <goal> from .claude/handoff.md. Read CLAUDE.md and the ADRs and docs that bind this work first, and list them in the handoff. Create the progress log for this run. Ask me what is unclear and how long CI usually takes (that decides the Review starts line), then stop.
     Claude saves the result as .claude/handoff-<topic>.md and creates the progress log named on the Progress log line from .claude/PROGRESS.md. Delete this comment in the result. -->

Coordinator = your main Claude Code session. Worktree = a second checkout of the repo made with `git worktree add`, so builders do not collide.

Kickoff: `Read .claude/handoff-<topic>.md and execute it. Start now.`

Progress log: `.claude/PROGRESS-<topic>.md`. Read it first, it is the source of truth.

## Goal

<What should be true when this run ends, and why it matters.>

## Rules of engagement

Every agent in this run reads these first. An ADR (architecture decision record) is binding: if the work needs to break one, stop and ask the owner.

- `CLAUDE.md`: <what it decides for this run, in one line>
- `docs/adr/<NNN-title>.md`: <what this ADR decides, one line per accepted ADR that touches this run>
- `<docs/...>`: <what this doc decides>

## Done when

- <Acceptance criterion per item, checkable.>
- Every PR green on its head SHA, reviewed once on the finished change (again only after a fix for something that blocked), <merged by whom>.

## Budget

<cap> hard cap. Park at <n>, stop new work at <n>. Take the baseline at the start.

## Roles

- Coordinator: plans, runs `.claude/ci-green.sh <pr> <pushed-sha>` in the background, runs `.claude/gate.sh <pr> <head-sha>`, merges if allowed, keeps the progress log and posts every update on the tickets.
- Builders (`implementer`): one ticket each, own worktree, follow `.claude/builder-rules.md`, stop at "pushed, PR open".
- Reviewer (`reviewer`): once per PR, on the finished change; when it starts is the next line. If it finds something that blocks, the builder fixes it and a new reviewer looks at the new head: one that already said "fix needed" looks for its own points and misses the rest. A reviewer runs the change in a scratch copy from round 1 and marks each verdict `executed` or `read only`. If you limit it (do not run the tests, the machine is busy), it says so at the top of its verdict, and you make up for it in a later round before the merge. After two review rounds in a row that end in "fix needed", the coordinator hands the next fix to a fresh builder, briefed from the progress log and the review findings, because the first builder's context is large by then.
- Reading and lookups: `scout` or `analyst` when the material is big and only the conclusion matters.
- Review starts: in parallel with CI <or: after CI is green. Usual CI time: <minutes>. Keep "in parallel" unless CI is fast or changes often fail in it.>

Parallel saves the CI wait on every round. It costs one wasted review when CI goes red, because the fix is a new head and needs a new reviewer. After CI is green fits fast CI, or changes that often fail in CI. The merge rule is the same either way: CI green and the review passed on the same SHA, checked by `.claude/gate.sh <pr> <sha>` and merged with `--match-head-commit`.

## Merge

Who may merge: <owner only, or the coordinator when the review passed>. Keep a small detached worktree of the default branch for the gate and run `.claude/ci-green.sh` and `.claude/gate.sh` from there. Waiting with `ci-green.sh` from the PR's worktree is fine for convenience, but the gate call that decides the merge runs from the default branch's copy. The recipe, with the first PR of a repo and what `gh` needs in the worktree, is in `docs/run-kit.md`, section "The gate worktree", in the folder you cloned the scaffold to (`~/project-scaffold` in its docs). Your project does not have that file. Before merging, run `.claude/gate.sh <pr> <sha the reviewer saw>`: it fails when CI is not green or the PR has moved since the review. Then merge with `gh pr merge <pr> --match-head-commit <sha the reviewer saw>`, so the merge itself refuses a newer head. If the repo has one summary check that decides, set `CI_CHECK` to its name (see the top of `gate.sh`).

To have the gate enforce who approves, export `CI_APPROVAL_LABEL` (for example `approved`) where the coordinator runs the gate. The label stands for an approval: either the owner puts it on the PR when satisfied, or the coordinator sets it after the review passed on the current head, if the owner decided so. Write which in the Merge line above. Builders and reviewers never add or remove the approval label: they use the same `gh` login as the coordinator, so the gate cannot tell who set it. `gate.sh` then reports NOT_APPROVED (exit 1) for a green PR until the label is there and was added after the head was pushed, so a later push needs a fresh label. Adding a label that is already on the PR makes no new label event, so after a push take it off and put it on again: `gh pr edit <pr> --remove-label <label>`, then `gh pr edit <pr> --add-label <label>`. `ci-green.sh` ignores the label. See the top of `gate.sh`.

## Open work

1. <ticket: one line>

## Lessons from earlier runs

- <only the ones that changed behaviour>
