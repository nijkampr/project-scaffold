# Handovers

When a driver hands an order over at the door, his device sends a message: the order, the driver and his carrier, the
number of boxes and the time. The gateway hands each one to `take`.

- `orders` has a row per order: who brought it, and when. The tip of the order is for him.
- A carrier is a company that drives for us. Its drivers have numbers like `DR-214`, and it pays them.
- The driver of an order is the one who brought it to the customer first.

## What the others get

The settlement worker keeps the driver of each order for the payouts, and a line for each handover for the cards. The
ledger service counts the handovers per day. Both get them from the messages, not from this store.

## Putting an order right

- The row is changed in place: `driver`, `carrier` and `msg` are those of the handover it is about.
- The settlement worker is not told by a change that is made here by hand or by a command. Its copy (`orders.driver` and
  `orders.carrier` of the payouts) is changed with it, and what it paid to somebody else is put right as its own page
  says.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a
  file in the repo. Log lines are thrown away after two weeks.
