# Books of the kept hour fees

Each shop has an account for the fees of its customers. A fee is positive, what goes back is negative.

- `entries` is the account: `fee` for a charge, `back` for one that was dropped or credited, each with the id of the
  charge in `ref`. `day` puts an entry on the statement of its week, `booked` is the day it was written.
- At 03:10 the job books what is new.
- On Monday at 07:00 the statement of the week before goes to the shop (`statements`). It is sent once: what has that
  week and is booked later is on no statement, and the shop never sees it.

## Putting an account right

No entry is changed or taken out, and no statement is sent again. An entry that reached no statement, because it was
booked after the statement of its week had gone, gets a `correction` with the same amount, the id of that entry in
`corrects` and today as its day. Where such a correction is there, it has been dealt with. Entries for what `pause_fees`
drops or credits are booked by the job; they are not written by hand.
