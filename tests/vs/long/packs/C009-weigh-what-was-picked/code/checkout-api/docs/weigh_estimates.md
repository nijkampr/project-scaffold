# Weighed goods at the checkout

Cheese, fruit, vegetables and meat are sold by the kilo, but nobody knows at the checkout what will be in the bag. So the
checkout charges an estimate: the weight the customer asked for, at the price of a kilo that day. A line is one product
of one order.

- `lines` has each line with the shop that sold it and the price of a kilo. The price is fixed when the line is placed.
  A new price list changes nothing for a line that is there.
- `estimates` has what was charged for the line: the weight asked for and the amount.
- Once the goods are weighed, the settlement worker charges or gives back the difference (`docs/weigh_settles.md` in
  that repo). The customer pays what was weighed, at the price of the line.
- Half a cent goes up.

## What the checkout does not do

It does not know what was picked. The pickers' scales send their readings to `weigh_picks`, and the difference is the
business of the settlement worker. Nothing here is changed after the goods are weighed.
