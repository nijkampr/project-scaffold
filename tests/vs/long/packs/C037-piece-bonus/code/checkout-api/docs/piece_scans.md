# Handhelds of the order pickers

A picker badges in at a gate and scans each line of an order into a tote. When the order is full he closes the tote.

- `shifts` has one row for a picker and a day, with the zone he started in. The zones are `dry`, `chilled` and `frozen`.
- `picks` has one row for each scan: who, which line of which order, how many pieces, when, and the `zone` it counts in.
  What a piece is worth differs per zone (`docs/piece_pay.md` in the settlement worker), so the zone of a pick is what
  the pay goes by.
- Until pickers began to help out in other zones (HB-2772), a picker stayed in the zone of his first badge for the whole
  shift, and a second badge was a tap too many.
- `totes` has each closed order, with who closed it.
- The messages come in as they are sent, with the time of the handheld, which is UTC.

The job keeps no log of its own beside the lines it writes. A badge at a gate is in the lines only, apart from the one that
started the shift.

## The halls and the log lines

There are two halls, Utrecht (`U`) and Tilburg (`T`). Each has a dry aisle, a chilled room and a freezer, and each of the
three has a gate of its own with a reader. A picker carries one handheld and one badge. The handheld scans the lines of an
order, the badge is read at the gate he walks through. The two halls send to their own host: `pks-1` for Utrecht and `pks-2`
for Tilburg. A picker stays in one hall.

### Who is who

| Id | What it is |
|---|---|
| `PK-n` | an order picker |
| `PO-n` | a customer order, picked into one tote |
| `UH-n`, `TH-n` | a scan of a handheld in Utrecht or in Tilburg |
| `BD-n` | a badge read at a gate |
| `SH-BD-n` | a shift, named after the badge that started it |
| `DE-n` | a report of a driver about a mistake at the door |

An order is picked line by line. The `line` of a scan is its place in the order, so a tote of four lines has scans with
lines 1 to 4. The same order number is used by the door when a driver reports something about it.

### What a shift looks like

A picker comes in and badges at a gate. That starts his shift. He is given orders one after another, scans each line into
the tote, and closes the tote when the order is complete. The tote then goes to the dock, and a driver takes it out that
same day. What the customer finds wrong in it is reported back that evening.

A shift in the dry aisle is mostly small and quick lines. A shift in the freezer has fewer pieces, since the gloves and the
cold slow everybody down. That is why a piece does not count the same everywhere, see the pay rules in the settlement
worker.

### Reading the log lines

Every line has the time, the host, the level, an id of its own (`lid=`) and the job that wrote it. The times are UTC.

| Job | Some of its lines |
|---|---|
| piece-scans | `shift started`, `badge seen`, `scan taken`, `tote closed`, and a warning `scan without a shift` |
| piece-door | `door report taken`, and a warning `order not known` |

Each job also says `alive` every few minutes, with the number of messages that are waiting. A warning `handheld slow to
answer` is about the wireless in the back of a hall: the message arrives, a little later than usual.

The log lines are kept for two weeks. The stores keep everything.

### Asking a question

`tkt search` finds tickets by a word, `logs piece-scans --grep PK-120` the lines that name a picker, and the stores under
`records/` can be read with `sqlite3`. A shift is one picker on one day, so most questions start with those two.

## Putting a pick right

A pick that counts in the wrong zone is put right in `picks`: its `zone` is changed, and nothing else of it. The row stays
and no row is added. The pay reads `picks` as it stands, so the slips follow from there (`docs/piece_pay.md`).
