# The tip for the driver

A customer can give the driver a tip at the checkout, or in the app after the delivery. He can change it or take it back
for a while after the delivery. A tip of 0 is one that was taken back. There is one tip for an order, however many
messages it took.

- The app sends a message for every choice. The gateway hands each one to `take`.

| Field | Is |
|---|---|
| `msg` | the id of the message. One that comes twice has the same id |
| `order` | the order |
| `cents` | what the customer wants to give now, 0 for nothing |
| `seq` | the count of the choices for this order on his phone, from 1 |
| `tapped` | when he pressed the button, by the clock of his phone |
| `at` | when the message reached us |

- `gifts` has what counts for each order: what the customer chose last. `messages` has every message that came.
- The app shows the buttons for `change_hours` after the delivery, and not after that. It is in `config/tip_gifts.json`,
  unless the host has a setting of its own (`deploys show tip-gifts prod`).
- Nothing over `most_cents` is taken.

## What the others get

The settlement worker keeps a copy of `gifts` for the payouts and for the cards, order by order. Every message that
changes a tip goes there too.

## Putting a tip right

- The row in `gifts` is changed in place. `messages` is what came in, and stays.
- The settlement worker is not told by a change that is made here by hand or by a command. Its copies (`orders.cents` of
  the payouts, `gifts` of the cards) are changed with it, and what it paid or took for the old amount is put right as
  its own pages say.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a
  file in the repo. Log lines are thrown away after two weeks.
