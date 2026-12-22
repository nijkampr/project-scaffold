# Customers

## Records

A customer has a number, a name and optionally a credit limit. `customer add`
prints the number, which the other commands ask for.

## Addresses

A customer can have several delivery addresses, added with `api.add_address`.
The first one is the default: a new order takes it, and `api.set_address`
chooses another while the order is a draft. An order without an address is
collected by the customer.

A country is two capital letters.

## Credit limit

`customer add NAME --limit 500.00` sets a limit in EUR. Without a limit, or
with a limit of zero, the customer can order without bound.

The limit is checked when an order is confirmed. What is open on the confirmed
orders of the customer, plus the total of the order being confirmed, shipping
and VAT included, must not be more than the limit. Payments and credit notes
free room again. A refused order stays a draft, without a shipping line.

Drafts do not count: they are not owed yet.

## Loyalty points

A customer has one point for every whole EUR 1.00 of net goods value on
confirmed orders, less the net value of what was returned. The count is over
the total of all orders, not per order. The shipping line earns nothing, and
VAT earns nothing.

Points are worked out when asked for, with `customer points`. A cancelled order
gives none.

## What is owed back

A return on an order that is already paid can leave the customer with money to
get. The statement shows it, and `order show` prints it under the order.
