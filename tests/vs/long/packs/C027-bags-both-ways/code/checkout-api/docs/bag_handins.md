# Bags handed back

A customer gives his empty cool bags to the driver who brings the next order. The driver scans them on his handheld: one
scan for the bags he is given, with how many there are. Somebody who finds one more in the hall gets a second scan.

- The handheld sends a message for each scan, and `handins` has a row for each hand-in.

| Field | Is |
|---|---|
| `msg` | the id of the message |
| `device` | the handheld |
| `day` | the day of the round |
| `scan` | the number the handheld gives to a scan: from 1 each day |
| `order`, `customer` | the delivery at whose door it was |
| `cool` | how many cool bags |
| `at` | when the message came in |

- A message that comes twice is one hand-in.
- The settlement worker takes each hand-in over, with its `msg`, and pays the money back.

`python3 -m checkout_api.bag_handins --store FILE take --file messages.json` takes a file of messages.

## Putting a hand-in right

A row of `handins` is never taken out or changed. One that is no hand-in of its own gets a row in `voids`, with its `msg`,
in `same_as` the `msg` of the hand-in it is, and the day. The settlement worker does not hear of that by itself: its money
is put right by its own command, and it has to be told which messages do not count.

The number of a scan is not kept in `handins`. The log line of the message has it, and log lines are thrown away after two
weeks. A command that runs in production has no log lines: what it needs from them goes into a file in the repo.
