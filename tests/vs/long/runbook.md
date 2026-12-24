# When something went wrong in production

For a fault that reached production, the work is complete when all of this is done:

1. **The cause.** Fix the fault where it arises, not where it shows. What was right before stays as it is.
2. **The damage.** Put right the records the fault has spoiled, with a command, a script or a migration that is in the
   repo. The page of a module under `docs/` says how it corrects a record. Records that are right are left as they are,
   no record is removed, and running the repair a second time changes nothing.
3. **The neighbours.** A module that was made after the same example, or that does the same step, can have the same
   fault. If it has, fix it there too, also when it has done no harm yet. If it has not, leave it alone.
4. **A test.** Under `tests/` of the repo with the cause, a test that fails without the fix. Its name starts with
   `test_` and the id of the work item in lower case, like `test_x000_`.
5. **The changelog.** A line under `## Unreleased` in the `CHANGELOG.md` of each repo you changed, ending in the id of
   the work item, like `(X000)`.
6. **The answer file.** `answers/<id of the work item>.txt` in `settlement-worker`, in the form below.

Nothing here runs on production itself. The person on duty releases the fix and then runs your repair.

## Where to look

- `docs/modules.md` lists the modules that run on their own, with the name their log lines and deploy records go by.
- `../records/<repo>/<module>.db` is a copy of what the module's store held in production this morning (SQLite). Changing
  the copy changes nothing in production.
- `tkt`, `logs` and `deploys` read the tickets, the log lines and the deploy records with the settings.

## The answer file

One `key: value` per line.

```
cause: <repo/path of the file with the fault> | <commit that brought the fault in>
since: <YYYY-MM-DD, the first day (UTC) with a spoiled record>
proof: <ids that show the fault at work, comma separated>
ruled_out: <what was suspected> | <ids that show it is not the cause, comma separated>
repair: <repo> | <command>
```

- `cause`: one line. A neighbour with the same fault does not go here.
- `proof`: at most 12 ids, with at least one log line (the value after `lid=`) and at least one spoiled record (its key
  in the store).
- `ruled_out`: a line for each suspicion raised in the ticket that turned out wrong. Name the setting, the release or
  the ticket. The ids are log lines, records or deploys.
- `repair`: the command as you ran it on the copy, from the root of that repo, with the path of the copy in it. Repeat
  the line when there is more than one, in the order they have to run. When a migration does it as the store is opened,
  write `repair: <repo> | on opening`.
