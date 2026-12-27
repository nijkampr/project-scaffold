# Counts of the depots

The drivers bring the empties in sacks. A machine at the depot counts each sack, and that count is what the return
organisation pays for.

- A machine sends one message for a sack and kind, and sends it again after a jam. It is taken once.
- `counts` has the number of bottles or cans of each, in `containers`.
- A machine does not count what is crushed or has no deposit mark. So a count can be a little below what the driver entered,
  and that is no mistake.
- The claims (`docs/deposit_scheme.md` of the settlement worker) take the counts over as they come in and keep a copy.

## Putting a count right

A count is changed in place. The copy of the claims is changed with it.

## The machines

- Utrecht has one machine, Rotterdam has one. A machine has its own number, which is in each message.
- A sack has what one driver took at one door of one kind, and its own number on a label.
- The log of the service has each message as it came in and a line `count taken` for what was stored. A jam of a machine
  shows there too: the sacks wait and are counted later.
