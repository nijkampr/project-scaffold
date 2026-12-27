# Bag levy

The council asks 0.15 (`levy_cents` in `config/bag_levy.json`) for every paper bag we hand to a customer, large or small, and
wants it day by day: the bags that reached a door that day. A bag that stays with us, because the order was called off, is
not handed to anybody.

- `packs` is each paper bag line of each packing list: one for an order, a hall and a kind, however often the bench prints
  it. `delivered` is set when the driver has handed the order over.
- At 02:45 the run files each day before that is not in `days`: how many bags, and the levy.
- On Monday at 07:00 the days that were not sent go to the council in one return, with any amendments. Filed and sent is
  what `sent_on` says.

## Putting a filed day right

- A day that was not sent is changed in place.
- A day that was sent is with the council. Its row stays, and the difference is a row in `amendments`, with the day, the
  bags and the cents (below zero when we filed too many). It goes with the next return.
- `days` and the amendments of a day add up to what the council should get for that day.

The day a delivery was made is not kept in this store. The log line of the message has it, and log lines are thrown away after
two weeks. A command that runs in production has no log lines: what it needs from them goes into a file in the repo.
