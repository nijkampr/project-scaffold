# The checkout of delivery fees

Delivery costs 2.00 (`fee_cents`). An order with a delivery pass pays nothing.

- `orders` has a row for each order: when it was placed, the day it is for, the goods and what it paid for delivery.
  `periods` has each period of a pass that was paid, `household` who shares one.
- An order goes on a pass of the member, or of the household he is in when he places it.
- A pass covers an order when the pass was bought before the order was placed, has not run out when it is placed, and the
  goods come to `minimum_cents` or more. The minimum is the one of the moment the order is placed
  (`deploys show pass-checkout prod` has its changes, and each order line in the log has the one it met).
- The fee is paid with the order when it is placed. `fee_cents` of an order is what was taken and is not changed
  afterwards. A fee that turns out not to have been due goes back as a row in `givebacks`, one for an order at most.
- A call off before delivery sends back all that was paid for the order, the fee too. It needs no giveback.
- A cancelled pass runs to the end of the day of the cancel.
- At 04:00 the payout run pays what is open in `givebacks` to the account of the member.

## Putting a fee right

A fee that was not due goes back with a giveback: `order_no`, the fee as `cents`, the day, `state` `open` and who made it.
An order has one giveback at most, so what support gave back from the desk is settled. Whoever makes a giveback also
writes the line for the member in `notes` (`order_no`, `member`, `day`): the mail of the morning goes by it.
