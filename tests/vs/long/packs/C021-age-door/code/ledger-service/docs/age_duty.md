# Duty on drink that comes back

Duty is paid on drink that is sold. What the hall scans back from a van was not sold, and the tax office pays the duty on
it back.

- `returned` has a row for each line the hall scanned back: `kind` (beer, wine or spirits), `qty` pieces, `contents` of a
  piece and its `unit`, as the supplier lists them. A litre is 100 cl or 1000 ml.
- The duty is `cents_per_litre` in `config/age_duty.json` for the litres of the line, rounded down.
- At 23:40 `python3 -m ledger_service.age_duty --store FILE claim --day YYYY-MM-DD` makes an `open` claim for each line
  of the days before that has none.
- Mondays at 08:00 `... file --day YYYY-MM-DD` sends the open claims to the tax office: `filed`.

## Putting a claim right

An `open` claim is changed in its row. A `filed` one is never changed: the difference goes in `corrections` (`claim`,
`cents`, `day`, `who`), negative when too much was claimed, and is settled with the next filing. Nothing is removed.
