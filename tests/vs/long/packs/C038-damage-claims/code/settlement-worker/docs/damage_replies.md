# Credit notes of the carriers

A carrier that does not agree with a claim answers with a credit note: what it will not pay of that claim. A desk person
types in the ones that come by post or mail.

- `credits` has a row for each note: the claim it is about, the carrier, `cents`, the day it arrived, how it came (`via`)
  and the reason the carrier gives.
- A note is kept as it arrived and is never changed. What a note does to the account of a carrier is in the books
  (`docs/damage_books.md` in the ledger service).
- A note that arrives a second time is left out.

## Looking a note up

`python3 -m settlement_worker.damage_replies --store FILE list --carrier NAME` prints the notes of a carrier in the order
of the days they arrived: the note, the claim, the cents, how it came and the reason. The log has `credit taken` for each
note that is new.

The reason is the carrier's own wording. Nothing here reads it; it is there for whoever wants to argue at the next contract
talk.
