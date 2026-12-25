# Gift cards

`cards` has a row per card, `moves` has everything that went on it or off it. The balance on the card row is the sum of its
moves.

The web shop loads cards and the tills in the shops take money off them. Both send messages:

| Field | Is |
|---|---|
| `event` | the id of the message |
| `kind` | `load` or `spend` |
| `card`, `cents`, `at` | the card, the amount, when |
| `spend` | the id of the payment, made by the till when the cashier presses pay |
| `order`, `till` | the order it pays for and where |

An order can be paid with more than one spend, also from the same card: somebody who comes back to the counter for one more
of the same thing has two.

A till that gets no answer sends its message again. How long it waits is in `config/gift_cards.json`, unless the host has a
setting of its own (`deploys show gift-cards prod`).

## Putting a card right

A move is what the shopper saw on the receipt, so it is never changed and never taken out. What was wrong gets a move of
kind `correction` with the amount (above zero when the shopper gets money back) and a remark that says why, and the balance
of the card follows. `cards.add_move` does both.
