# Progress log: <topic>

The record of this piece of work. The main session keeps this file and updates it after every step (started, PR opened, CI result, merged sha, deployed, ticket closed). Helper agents report to the coordinator and do not edit it. Compaction is lossy, this file is not. This file is tracked in the repo: no secrets in it.

<!-- Replace the placeholder row, the placeholder Blocked item and the placeholder note below with the first real ones. A placeholder left behind is read as a real entry. -->

Budget (optional): <limit and unit, for example 6 PRs merged, 12 review rounds or 8 hours> · pause at <n> · no new work at <n> · started <date and time>
<!-- The limit is in a unit the coordinator can count itself: PRs, review rounds or hours of wall-clock time (read the clock with `date`). A session cannot read /usage or the status line, those are displays for you. For a dollar stop, you give the figure at each milestone. Delete the line if you set no limit. -->

| Item | Status | PR | Head | CI | Merged | Notes |
|---|---|---|---|---|---|---|
| <ticket> | todo | | | | | |

## Decisions

- <date> <decision and why>

## Blocked / needs the owner

- <item: what is needed from whom>

## Notes

Dated notes, newest last. Append a note, never rewrite one. The table above is the current state. Each note ends with a line "Next: ..." that tells a fresh session where to start. At a milestone, prune old notes down to what still matters: git keeps the history. The `handoff` and `pickup` skills write and read these.

### <YYYY-MM-DD> <short title>

<What happened, what was decided and why, what the owner answered, gotchas, anything parked.>

Next: <the first thing a fresh session does>
