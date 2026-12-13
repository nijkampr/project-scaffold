# Ledger: <topic>

Source of truth for this run. The coordinator (the main session) updates it after every step (started, PR opened, CI result, merged sha, deployed, ticket closed). Helper agents report to the coordinator and do not edit it. Compaction is lossy, this file is not.

Budget (optional): <cap> · park at <n> · stop new work at <n> · baseline <figure and time>
<!-- The budget is a cost cap for this piece of work. Read the spend from /cost in Claude Code or your usage page. Delete the line if you do not track cost. -->

| Item | Status | PR | Head | CI | Merged | Notes |
|---|---|---|---|---|---|---|
| <ticket> | todo | | | | | |

## Decisions

- <date> <decision and why>

## Blocked / needs the owner

- <item: what is needed from whom>
