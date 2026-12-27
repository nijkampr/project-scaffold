# Mistakes found at the door

A driver reports what is not right when the customer opens the crate: a line with the wrong goods or the wrong number
(`wrong`), or a line that is not there at all (`missing`). Each report is a row in `errors`, with the number of pieces.

- A mistake is for whoever picked that line. The pay takes points off for it (`docs/piece_pay.md` in the settlement
  worker), so it has to be the right one.
- A line that nobody scanned has no row in `picks`. Such a line is for who closed the tote: he said the order was full.
- `picks` and `totes` here are copies of what the handhelds sent. They are complete and right: the handheld that scans a
  line says who holds it.
- `day` is the day the order was picked. A report comes in the same day, when the order is delivered.

## Putting a report right

A report that is charged to the wrong picker is put right in `errors`: its `picker` is changed, the row stays, and no row
is added. The pay reads `errors` as it stands.
