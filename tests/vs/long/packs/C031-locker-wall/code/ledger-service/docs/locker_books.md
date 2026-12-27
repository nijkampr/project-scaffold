# Handling of returns from the lockers

A shop pays `handling_cents` (`config/locker_books.json`, unless the host has a setting of its own: `deploys show locker-books
prod`) for each parcel of its orders that comes back from a locker and has to go onto the shelves again.

- `incoming` is what the settlement worker sends about its returns (`docs/locker_returns.md` there): a message has a `kind`,
  and `ref` is the return it is about.
- At 03:10 the run books the new messages in `entries`, below zero when the shop pays.
- On Monday at 07:00 every shop gets a statement of the week before, Monday to Sunday, and the money moves.

## Putting an entry right

- As long as the week is open, an entry can be changed in place.
- When the statement of its week was sent, entry and statement stay as they are, the shop has them on paper. The amount is
  moved with an entry of kind `correction` in the week that is open now, with the wrong entry in `corrects`.
