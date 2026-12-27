# Checkout lanes

A lane sends each sale when it is paid. A sale has one line for each kind of goods, with the number of pieces or the
grams in `qty`, what was taken for them in `cents`, and the card it was paid with in `payer`.

- `changes` is the price list, taken over as the buyers enter it (`docs/label_prices.md`).
- A line costs what the change says that holds at the moment of the sale. Goods sold by the kilo cost the price times the
  weight, half a cent up.
- What was taken stays on the line as it was. When money goes back for a line later, `repaid` says how much of it has gone
  back, by any way. Whoever gives money back writes it there, and nothing else does.

## What a lane sends

A sale comes with `sale`, `shop`, `at`, `payer` and `items`, and each item with `sku` and `qty`. `at` is the moment the
sale was paid, so a price that starts while somebody stands in the queue counts from there. A sale that comes a second
time is not rung up again. Goods that have no price at that moment get no line, and the lane says so in its log lines.
