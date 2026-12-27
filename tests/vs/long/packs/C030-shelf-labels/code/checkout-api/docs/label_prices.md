# The price list

The buyers set what goods cost. The list is the same in all shops.

- A change in `changes` says what goods (`sku`) cost from `starts` on: `cents` for a piece, or for a kilo when `per` is
  `kg`. All hours here, on the shelves and at the checkout are UTC.
- A multi-buy price is `multi` pieces for `multi_cents` together, beside the price of one piece in `cents`. With `multi`
  1 there is none.
- A change holds from its start until a later one starts.
- The buyers enter a change the day before it starts, or earlier.
- A change that was entered wrong is withdrawn (`state`) and entered again.

## What the tool of the buyers sends

One message for each change, with the same names as the columns of `changes`. `entered` is the moment the buyer saved it
and `buyer` is who did. A message that comes a second time is kept once, by its `id`. A change for one shop only does not
exist: what differs between shops is when their shelves and their lanes hear of it.
