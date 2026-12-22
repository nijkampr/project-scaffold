# Customers

## Records

A customer has a number, a name and optionally a credit limit. `customer add`
prints the number, which the other commands ask for. `customer edit` changes
the name and the credit limit.

`customer list` shows every customer by number, and with `--blocked` only the
blocked ones. `customer show` prints one record with its addresses.

## Importing

`customer import` adds the customers of a CSV file. The column `name` is
required; `contact`, `email`, `phone`, `street`, `city` and `country` are
optional, and a street makes a first address. One bad row refuses the file.

## Contact data

A customer can have a contact person, a mail address and a phone number, all
set with `customer edit`. The mail address needs an `@` and a dot after it. A
phone number is digits, spaces, brackets and hyphens, with a `+` in front if
wanted. An empty text removes the value.

## Blocking

`customer block` needs a reason. A blocked customer cannot get a new order,
have a draft confirmed or have an order copied. What was confirmed before stays
as it is and can still be paid and returned. `customer unblock` lifts it.

## Addresses

A customer can have several delivery addresses, added with `address add` and
listed with `address list`. `address remove` deletes one that no order is
delivered to.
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
