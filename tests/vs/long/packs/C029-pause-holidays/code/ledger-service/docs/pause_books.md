# Books of the kept hour fees

Each shop has an account for the fees of its customers. A fee is positive, what goes back is negative.

- `entries` is the account: `fee` for a charge, `back` for one that was dropped or credited, each with the id of the
  charge in `ref`. `day` puts an entry on the statement of its week, `booked` is the day it was written.
- At 03:10 the job books what is new.
- On Monday at 07:00 the statement of the week before goes to the shop (`statements`), once.

## Putting an account right

No entry is changed or taken out, and no statement is sent again. Every entry is booked by the job, on the day it is
written; none is written by hand.
