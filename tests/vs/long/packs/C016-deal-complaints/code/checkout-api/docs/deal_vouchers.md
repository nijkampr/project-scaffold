# Deal vouchers

A code takes a fixed amount off an order, on top of the deals. The app asks as the customer types it, and again whenever it
puts the order together anew. `ask` answers with the cents.

- The order has to reach the minimum in goods, counted after the deals have taken off theirs. The minimum is `min_cents` in
  `config/deal_vouchers.json`, unless the host has a setting of its own (`deploys show deal-vouchers prod`).
- A code is for one order. Once an order has it, it stays with that order: more can be added to an order and nothing taken
  off, so what reached the minimum once still does.
- `orders` has for each order that asked the goods, the cents off and when it asked last.
- At 05:35 `charge` settles the orders that are delivered that day.

## Putting a code right

- An order that is `open` is changed in place: `cents` gets what the code is worth.
- An order that is `charged` was paid without the money off. Its row stays, and the customer gets a row in `credits` for
  what the code is worth.
- A code that an order has is that order's. It is not handed out again.

## In the log

The job is `deal-vouchers`. Each time the app asks there is one line: `code taken` with the goods and the cents off, or
`code refused` with the goods and the reason. `unknown` is a code we never handed out, `spent` a code that cannot be had any
more, and `under` an order with too little in goods. The store keeps only the last answer for an order.
