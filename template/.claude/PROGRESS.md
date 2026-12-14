# Progress log: <topic>

The record of this piece of work. The main session keeps this file and updates it after every step (started, PR opened, CI result, merged sha, deployed, ticket closed). Helper agents report to the coordinator and do not edit it. Compaction is lossy, this file is not.

Budget (optional): <cap> · park at <n> · stop new work at <n> · baseline <figure and time>
<!-- The budget is a cost cap for this piece of work. Read the spend from /cost in Claude Code or your usage page. Delete the line if you do not track cost. -->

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
