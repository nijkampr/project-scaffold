# Picking fresh goods

Each hall books its fresh goods in as lots, and the pickers scan every pack that goes into a parcel. This module keeps
both. The money back for a date that is near goes by what is here (`docs/shelf_credits.md`).

## Lots and scans

- `lots`: what came in, for a hall, with the best-before date of the delivery note and the day it was booked in.
- `scans`: a row for each message of a scanner: the line of the order, the parcel, the lot the packs were taken
  from, how many, the best-before date (`bb`, as `2026-04-07`) and the time. The scanners work by radio and send a
  message again when they got no answer, so a message (`msg`) can be there twice. It is one pick.
- A line is picked from one lot.
- The scanners drop their messages as lines of JSON, `take --file` reads them. A parcel is closed when its last pack
  is in, before the van leaves.

## The date of a pack

A scanner reads the date off the pack and sends it with the message. `bb` of a scan is that date, the one the customer
finds on his pack. The older scanners in Utrecht write it with the day first (`07-04-26`), the others as
`2026-04-07`. Where the print can't be read, the scanner sends no date and the date of the lot stands.

## Putting a scan right

A scan says what a picker did. Its message, line, parcel, lot, packs and time never change. The date is corrected in
place when it is not what was on the pack. A repair command has the store and no log lines: what it needs from those
goes with it in a file in this repo.
