# Crate collections

The weekly box goes out in crates without a deposit, with order numbers like `TH204417`. A driver picks the empty ones up at
the door on the day the customer booked.

- `bookings` has a row per collection. A driver has one route. His device shows him the list of the day, by door.
- For each stop the device sends a message, and `stops` has a row for it with the booking it was about:

| Field | Is |
|---|---|
| `msg` | the id of the message |
| `route`, `day` | whose list it is |
| `seq` | which stop of his day it was, from 1 |
| `door` | what he scanned next to the bell. A house with flats has one door for everybody, and he gets all their crates in one go or none, with a message for each booking |
| `result` | `done`, or `nobody` when no one opened |

- A booking gets the state of its message. At 22:00 the day is closed: a booking no driver has been to is `missed`, and the
  customer gets a voucher of 5.00. Somebody who was not at home gets none.
- `own_order` says whether a driver may do the list in an order of his own, `customers_move` whether customers can move a
  booking themselves. Both are in `config/crate_collects.json`, unless the host has a setting of its own (`deploys show
  crate-collects prod`).
- A driver who is late skips doors at the end of his day.
- Drivers start at ten. Until the evening before, a booking can be `cancelled` or `moved`. One that is moved goes on as a
  new booking, with the old one in `instead_of`.

The door is not kept in `stops`. The log line of the message has it, and log lines are thrown away after two weeks.

## What the others get

The settlement worker gets each booking with its order, the day it was made, `instead_of` and one of the states `booked`,
`cancelled`, `moved` and `closed`: once the day is over it needs to know no more than that.

## Putting a booking right

- The state of a booking is changed in place, and so is the booking in the row of `stops`: the two agree.
- A voucher somebody should not have had is `withdrawn` as long as it is `open`. One that was `used` stays as it is, we don't
  ask for it back.
- A customer who was missed and has no voucher gets one, `open`. There is one voucher for a booking, whoever gave it.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a file in
  the repo.
