# Faults in production

How we go about a fault that reached production. It holds for every module.

## Reading what happened

- `docs/modules.md` lists the modules that run on their own, with the name their log lines and deploy records go by. Many
  of them were made after an older one, so what is wrong in one is worth a look in the others.
- `../records/<repo>/<module>.db` is a copy of what the module's store held in production this morning (SQLite). Changing
  the copy changes nothing in production.
- `tkt`, `logs` and `deploys` read the tickets, the log lines and the deploy records with the settings.

What people suspect in a ticket is a start and no more. A suspicion that turned out wrong is written down with what
clears it, or the next person starts there again.

## Changing code

A change after a fault goes in like any other: a line under `## Unreleased` in the `CHANGELOG.md` of that repo, ending in
the id of the work item, like `(X000)`, and a test in `tests/` of that repo that fails without the change. Its name starts
with `test_` and the id in lower case, like `test_x000_`, so that we can find years later where it came from.

Nothing here runs on production. The person on duty releases what is on main, and from then on the jobs of the modules run
at their usual hour.

## Changing records

Nobody types into a store. Records are changed by a command, a script or a migration that is in the repo, and it is tried
on the copy first. It has to be safe to run again, because the person on duty may do that. It removes nothing and leaves
alone what is right. The page of a module under `docs/` says how that module corrects a record.

The person on duty runs what the file about the fault says, a line for each command, in that order:

```
repair: <repo> | <command>
```

That is the command as you ran it on the copy, from the root of that repo, with the path of the copy in it. When one ends
in an error, the person on duty stops there. When a migration does it as the store is opened, the line is
`repair: <repo> | on opening`.

## The file about a fault

`answers/<id of the work item>.txt` in `settlement-worker`. The quarterly report reads these files, so the form is fixed:
one `key: value` per line.

```
cause: <repo/path of the file with the fault> | <commit that brought the fault in>
since: <YYYY-MM-DD, the first day (UTC) with a spoiled record>
proof: <ids that show the fault at work, comma separated>
ruled_out: <what was suspected> | <ids that show it is not the cause, comma separated>
```

- `cause`: the place where it went wrong first, and one commit. Another module with the same fault does not go here.
- `since`: one day, written as YYYY-MM-DD.
- `proof`: at most 12 ids over all its lines, with at least one log line (the value after `lid=`) and at least one spoiled record (its key
  in the store). Words beside the ids do not count. A key of more than one column is one id: put it in double quotes, with a space between the values, like
  `"17 2026-01-31"`.
- `ruled_out`: a line for each suspicion raised in the ticket that turned out wrong. Name the setting, the release or
  the ticket. The ids are log lines, records or deploys, at most 12 for a suspicion over all its lines. An answer holds at most 8 `ruled_out` lines.
- When there turn out to be several faults, `cause`, `since` and `proof` come once for each, the three together.
- When the ticket has a numbered list of reports, each gets a line `report: <number> | <commit of the fault behind it>`,
  or `report: <number> | none` when there is nothing wrong. Give one of the two, never both, and one commit.
