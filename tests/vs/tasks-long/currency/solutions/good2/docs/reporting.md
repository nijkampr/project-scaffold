# Reporting

A figure that adds up more than one order (a report, a statement, a limit, a threshold, points) is in EUR; an amount in another currency is converted before it is added. A line about one order, in the overdue list or on a statement, is in that order's currency.

Only confirmed orders count. A period includes both its first and its last day.

## Sales: `report sales`

Figures: per SKU the quantity and the net value, and for the whole period net,
VAT and gross. Shipping fees are listed under `shipping`. Date basis: an order
counts on its confirmation date; a return takes quantity and value off on the
date of the return.

## VAT: `report vat`

Figures: per VAT rate the net value and the VAT, and both totals. Date basis:
the same as for sales.

## Top customers: `report top-customers`

Figures: per customer one gross amount, of all confirmed orders less all
credit notes, over all dates. The ranking is by gross, largest first; equal
amounts are listed by customer number. `--limit` keeps the first few.

## Overdue: `report overdue`

Figures: per invoice with something open the invoice number, order, customer,
due date and open amount, the earliest due date first. Each open amount is one
order's and is in the [currency](currencies.md) of that order. Date basis: without
`--date` every open invoice is listed; with `--date` only those due before
that day, each with the days it is late.

## Daily: `report daily`

Figures: per day the number of orders and the net, VAT and gross value,
shipping included. Date basis: confirmation date for orders, return date for
returns. A cancelled order no longer counts on any day.

This report reads the stored table `daily_sales`; see
[architecture](architecture.md). Returns can make a day negative.

## Aging: `report aging`

Figures: per customer the gross amount still open in the buckets current, 1 to
30, 31 to 60 and over 60 days past due, and the total. It goes by gross: what
is left of the invoice total after payments and credit notes. Date basis: days
past due are counted at `--date`; without it, at the newest date on record of
any order, payment or return.

## Stock value: `report stock-value`

Figures: per product the units on hand and their value at today's selling
price, and the total value. A product below zero counts as nothing. It reads
products and stock movements only.

## Quantity reports

These count units and show no amounts.

| Command | Figures | Date basis |
|---|---|---|
| `report units` | per SKU the units sold and returned | confirmation date, return date |
| `report returns` | returned units per SKU and reason | return date |
| `report unsold` | products on sale without a sale | confirmation date |
| `report backorders` | per SKU what is short and the confirmed orders that hold it | all dates |
| `report movements` | per SKU the units in and out of stock | date of the movement |

## Catalog reports

`report price-changes` lists each price change with a day in the period, with
the old and the new price. `report categories` shows the number of products and
the units on hand per category.

## Purchases: `report purchases`

Figures: per supplier the number of invoices and their value in EUR, and the
total. Each invoice is converted at its own rate, line by line, as on the
[purchasing](purchasing.md) page. Date basis: the invoice date.
