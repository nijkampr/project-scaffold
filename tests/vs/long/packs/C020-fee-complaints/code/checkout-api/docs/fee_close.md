# What a delivery costs

The checkout shows a price when a customer orders (`quotes`): the price of the kind of window, `rates` in
`config/fee_close.json` unless the host has a setting of its own (`deploys show fee-close prod`). The kinds are `day`,
`evening` and `hour`, the window of one hour.

At 22:00 the close makes the price of every order of the next day final, in `fees`. Settlement takes it over that night
(`docs/fee_debits.md` there) and nothing is sent a second time, so a change made after that night is made there as well.

- What an order holds is in `orders`: `goods` is the basket as it is, `off` what the codes of a campaign take off it. A
  cancelled order has no price.
- A customer pays the price that was quoted to him, also when the list has changed since.

## Putting a price right

A row of `fees` is what the order costs and is changed in place. It only ever goes down: we don't ask a customer for more
afterwards. The money is settlement's (`docs/fee_debits.md`), which holds a copy of the price for each order it has taken
over; the copy changes with the price.

## What the checkout hands in

`orders.place` keeps an order when the customer confirms it, with the window he picked and the basket, and beside it the
quote: what the basket held then, what was taken off, what was shown for delivery and from what size it would have been
free. `orders.cancel` calls an order off as long as it has no price. After the close the order is on the list of a van and
support deals with it. Nothing else writes a quote, and a quote is not changed: it says what the customer saw.

## Looking something up

The log of `fee-close` has a line for every order placed, changed, called off and closed, and one for every waiver that was
used. The store has the orders as they are now, so it does not say what a basket held at a given moment: the quote says what
it held at the start, and the log what happened to it since. Logs are kept for thirteen days.
