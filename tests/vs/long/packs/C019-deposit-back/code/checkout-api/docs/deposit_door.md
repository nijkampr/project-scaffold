# Deposit at the door

A driver takes the empties a customer hands to him. He counts them per kind and enters each count on his handheld.

- A count is a hand-in: a row in `handins`, with the account of who handed it over (`card`) and, when it was at a delivery,
  the order.
- A second count of the same kind at the same order takes the place of the first one.
- The handheld sends a message again when it gets no answer. A message that comes twice is taken once.
- A driver who entered something that was never there takes it off again. The hand-in is then `void`.
- The payouts of the settlement worker take a hand-in over as it comes in (`docs/deposit_payouts.md`). A hand-in that is
  changed after that does not change there by itself.

## Putting a hand-in right

A hand-in that should not count is set to `void`, never removed. One that counts for less has its `count` changed. Do the
same in the copy of the payouts.

## The handheld

- A handheld that has no signal holds its messages and sends them when it has one again. The log of the service then says
  how long a message was held. Messages of one handheld arrive in the order they were made.
- The log has each message as it came in, and a line `hand-in taken` for each one that became a row.
- A customer sees his hand-ins in the app as his receipt of empties, one line for each count.
- The driver does not check what is in a sack against the screen. What he enters is what the customer gets back, which is
  why the depot counts again.
