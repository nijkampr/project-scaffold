# Permits and objections

A town can give a van a permit to stand where others may not: for one plate, in one town, on the days of a period, between two
times of day. The desk asks for it and types in what the town answers. A notice for a van that stood there with a permit is
objected to.

- `permits` has one line per permit: `from_day` and `to_day` are the period that was asked for, `open_at` and `close_at` the
  window of a day (both ends count, UTC like the notices). `state` is `asked`, `granted` or `refused`. `decided_on` is the date
  of the town's decision, `entered_on` the day the desk typed it in.
- A permit is good from the town's decision and inside its period. The letter of the town is what counts, not the day
  somebody typed it in.
- `seen` is the copy of the matched notices.
- The night run at 22:00 checks every notice once. `checks` says which permit covered it, or none; for one that is covered it
  makes a line in `contests`.
- On Wednesday at 06:00 the open objections are sent. A town that agrees answers, and the books get its decision.
- We pay a fine whether we object or not, and charge it on the same way. An objection gets the money back.

## Putting an objection right

An objection that should not have been made is set to `withdrawn` while it is `open`. One that was `sent` stays as it is, and a
line in `retractions` takes it back. None is removed.
