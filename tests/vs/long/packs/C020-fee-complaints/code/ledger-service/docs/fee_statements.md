# Deliveries on the quarter's statement

At the end of a quarter every customer gets a statement with what each delivery cost him. The checkout sends each price the
night it closes (`feed`, a copy of what was sent), and at 02:40 a line is written for it (`lines`).

- A line says what the order costs. When a price is put right, its line is changed in place. Nothing of this quarter has
  gone to anybody yet.
- What was waived at the door or paid back is not on these lines: the account of the customer shows that.

## What the job does not do

It writes a line once and never goes back to it: a price that is put right in the checkout does not reach a line by itself,
and whoever puts the price right takes the line along. The log of `fee-statements` names every line with its order, its
customer and its amount. A customer who asks before the quarter ends is told what the line says.
