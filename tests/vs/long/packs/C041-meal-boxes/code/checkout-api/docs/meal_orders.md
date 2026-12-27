# Meal boxes: orders

A meal box is a recipe with its ingredients, sold as one thing, for two or for four. The customer orders it up to a few
days ahead. A box has a price of its own: it is not the sum of what is in it, and an ingredient that is bought on its own
may cost less or more than its part of the box.

- `orders` has each box that was ordered: the box, for how many, the day it is delivered and what was charged. An order
  that is `cancelled` before the hall plans its day costs nothing and is never packed.
- The price is the one of the day the order was placed. An order keeps what was charged: the row is not changed later, also
  not when the price was wrong.
- `adjustments` is money a customer got back, by support (with a name in `who`) or by a job. It is always above zero.

## Putting an order right

When a customer was charged too much, the difference is a new row in `adjustments`. What support gave back before counts:
together the rows of an order are never more than what was charged too much. We do not ask for money after the fact, so an
order that was charged too little stays.
