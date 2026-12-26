# Deal gifts

With some deals goes a code for a free thing, such as a pot of herbs with a week of pasta. The app asks with `ask` and puts
the answer in the order.

- A gift code is for one order, the way a voucher is (`docs/deal_vouchers.md`): once an order has it, it stays with that
  order, however often the order asks.
- `orders` has for each order that asked what it got last.
- A row with no `gift` for a code that is that order's own means the pot was not packed. The desk settles those by hand.

## In the log

The job is `deal-gifts`, with one line each time the app asks: `gift given` or `gift refused`, the order and the code.
