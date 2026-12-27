# What the walls cost

Both suppliers bill per event message of a wall (a parcel put in, a box opened, a code turned away), 2 cents each. A message a wall sends a second time, because it did not hear from us,
is billed again: the supplier counts what it sends, not what happened. So the count here is of messages, every one with a
`msg` of its own, and it is meant to be that: it has to match their invoice.

- `movements` has each message with its wall, box and the number the wall gave the event (`seq`).
- At 03:30 the run writes the days before in `costs`.
