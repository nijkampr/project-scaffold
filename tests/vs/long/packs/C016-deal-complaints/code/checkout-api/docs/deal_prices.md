# Deal prices

What an order costs. A deal takes money off one product: a percentage off each (`off`), or so many for the price of fewer
(`multi`: `buy` 3, `pay` 2 is three for two). A deal runs from `first_day` to `last_day`, both whole days in UTC, and is
over at midnight. Weekly deals run Monday to Sunday, day deals one day.

- An order gets the deals that run when it is placed.
- `add` puts more on an order that has not been charged. Nothing is ever taken off one.
- A group of a `multi` deal is counted over all the order holds of that product.
- `lines` has what the order holds: units, the shelf price of one, what the deal takes off the line, and the deal.
- At 05:30 `charge` takes the money of the orders that are delivered that day. From then on the order is `charged`.
- When an order is priced with money off, the books of the shops are told what the whole order has off.

## Putting a price right

- An order that is `open` is changed in place: its lines get what they should have been.
- An order that is `charged` keeps its lines and `paid_cents`. When the customer paid too much, he gets a row in `credits`
  for the difference. When he paid too little, we don't ask for it.
- What we put right on an order later is ours to bear: nothing more goes to the books of the shops.
- A row in `credits` is money on the customer's account and never changes. The desk writes them too, with its own `why`.

## In the log

The job is `deal-prices`. `order priced` says for an order which day's deals it was priced with, the goods and the money off.
`order changed` says that more was put on it and how many units. `order charged` says what was taken. A search for the order
number shows all of them in the order they happened: `bin/logs deal-prices --grep NW0000000`. The store keeps what an order
looks like now, so how it got there is only in these lines.
