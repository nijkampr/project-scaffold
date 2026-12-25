# Money back for a near date

When a fresh pack reaches the door with fewer days left than we promised, the customer gets the price of that pack
back. Nobody has to ask.

## What is owed

- The promise and the price of a pack are on the line of the order (`docs/shelf_promise.md` in the checkout repo), the
  packs and their dates in the scans of picking (`docs/shelf_picks.md`).
- The days left of a pack are its date less the day the parcel was left with the customer. Fewer than the promise of
  the line and that pack is owed; as many as promised is what we said, and nothing is owed.
- Only the packs that are too near are owed, each at `unit_cents`. A marked down line has no promise and gets
  nothing.
- A line in `by_hand` was paid by support, in full. It is settled and gets nothing more.
- A credit is per parcel.

## The door

A carrier sends a message for each parcel at each visit (`door --file`). `parcels` says which order a parcel is of and
which hall packed it, `doors` keeps every message, `drops` has the day a parcel was left with the customer. `result`
is `door` (handed over), `neighbour` or `porch` (nobody opened, left in the porch: the customer has it).

## The runs

- At 02:30 the run makes a credit for every parcel that was dropped before that day, has no credit and is owed one. It
  reads the lines and the scans from their stores (`--lines`, `--picks`).
- On Monday at 06:00 the open credits go to the bank.

## Putting a credit right

- A credit that is `open` is changed in place. One that should not be there at all becomes `withdrawn`; it stays,
  and is not made again.
- One that was `sent` is what the customer has on his account, so its row never changes. When it was too little, the
  customer gets another credit for the same parcel, with the difference as its amount and the first one in
  `corrects`. When it was too much we don't ask it back: the difference is a row in `write_offs`, one for a credit.
- A credit is always above zero, and a new one is `open`.
- What a parcel got is the sum of its credits that are not `withdrawn`, less what was written off.

The books of the halls take over new credits and write-offs by themselves in the night after, each of them once. When
an `open` credit changes after that night, nothing tells the books, so they have to be put right as well
(`docs/shelf_books.md` in the ledger repo): the two agree on what every order got.

A repair command has the stores and no log lines. What it needs from those goes with it in a file in this repo.
