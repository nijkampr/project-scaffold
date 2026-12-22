# Command line

```
python3 -m shop --db F --config F COMMAND ...
```

`cli.main.main(argv)` is the entry point and returns the exit code; tests and
scripts may call it. The code is 0 when the command worked and 2 when it did
not, with one line on standard error. `--help` works on every command.

`--db F` is the database file and `--config F` the
[configuration](config.md). Both are always needed. `D` below is a date
written YYYY-MM-DD, `AMT` an amount such as `12.50`.

## Setup and upkeep

| Command | Does |
|---|---|
| `init` | make the database, or upgrade it |
| `maintenance rebuild` | recompute the daily summary |
| `maintenance verify` | list what does not agree |
| `maintenance purge --before D` | cancel drafts dated before D |
| `maintenance stats` | the schema version and the number of records |
| `audit show ORDER` | the audit entries of an order, one `SEQ ACTION name=value ...` per line |

## Products and customers

| Command | Does |
|---|---|
| `product add SKU NAME PRICE [--category NAME] [--reorder-level N]` | add a product, prints the SKU |
| `product price SKU PRICE [--date D]` | change the price |
| `product list [--retired]` | the products on sale |
| `product show SKU` | one product |
| `product history SKU` | every price change |
| `product price-list --date D` | the prices of a day |
| `product rename SKU NAME` | change the name |
| `product category SKU NAME` | put into a category |
| `product supplier SKU SUPPLIER` | choose the usual supplier |
| `product retire SKU` | stop selling |
| `product restore SKU` | sell again |
| `product import F [--date D]` | add and reprice products from a CSV file |
| `find TEXT` | products, customers and suppliers by name |
| `category list` | categories with the number of products |
| `category rename OLD NEW` | rename |
| `category raise NAME PERCENT [--date D]` | raise every price of a category |
| `customer add NAME [--limit AMT]` | add a customer, prints the id |
| `customer points CUSTOMER` | prints the loyalty points |
| `customer list [--blocked]` | the customers, or the blocked ones |
| `customer show CUSTOMER` | one customer with its addresses |
| `customer edit CUSTOMER [--name NAME] [--contact NAME] [--email ADDRESS] [--phone NUMBER] [--limit AMT]` | change a record |
| `customer block CUSTOMER --reason TEXT` | stop the customer from ordering |
| `customer unblock CUSTOMER` | let the customer order again |
| `address add CUSTOMER STREET CITY [--country CC]` | add a delivery address, prints the id |
| `address list CUSTOMER` | the addresses, default first |
| `address remove ADDRESS` | delete an address no order uses |
| `customer import F` | add customers from a CSV file |

## Orders

| Command | Does |
|---|---|
| `order new CUSTOMER --date D [--currency CODE]` | make a draft, prints the order id; EUR unless a [currency](currencies.md) is chosen |
| `order set-currency ORDER CODE` | change the currency of a draft and price its lines again |
| `order add ORDER SKU QTY` | add a line, prints the line number |
| `order discount ORDER LINE PERCENT` | set the discount of a line |
| `order confirm ORDER --date D` | confirm a draft |
| `order cancel ORDER` | cancel |
| `order copy ORDER --date D` | new draft from an order, prints the id |
| `order show ORDER` | print the order |
| `order list [--customer CUSTOMER] [--status S]` | orders without amounts |
| `order history ORDER` | the status changes |
| `order reference ORDER TEXT` | set the customer's order number |
| `order set-qty ORDER LINE QTY` | change the quantity of a line |
| `order remove-line ORDER LINE` | take a line off a draft |
| `order set-address ORDER ADDRESS` | choose the delivery address |
| `order note ORDER TEXT --date D` | add a note, prints its id |
| `order notes ORDER` | print the notes |
| `pay ORDER AMOUNT --date D [--reference TEXT]` | book a payment in the currency of the order, prints what is open |
| `return ORDER LINE QTY --date D [--reason R] [--no-restock]` | take goods back, prints the return id |
| `returns list [--order ORDER]` | what came back, without amounts |

## Purchasing

| Command | Does |
|---|---|
| `supplier add NAME [--invoices-in CODE] [--email ADDRESS]` | add a supplier, prints the id |
| `supplier list` | the suppliers |
| `supplier show SUPPLIER` | one supplier, its products and awaited goods |
| `purchase receipts` | every receipt |
| `supplier edit SUPPLIER --email ADDRESS` | change the mail address |
| `purchase add SUPPLIER NUMBER --date D --line SKU:QTY:PRICE [--invoiced-in CODE]` | enter an invoice, prints the id; repeat `--line` |
| `purchase show INVOICE` | lines, totals and receipt |
| `purchase list [--outstanding]` | invoices, or those whose goods have not arrived |
| `purchase receive INVOICE --date D` | book the goods into stock |

## Stock

| Command | Does |
|---|---|
| `stock show [SKU]` | stock on hand |
| `stock movements SKU` | the movements of a product |
| `stock backorders` | products sold beyond stock |
| `stock reorder` | what to order and from whom |
| `stock count-start --date D` | start a count, prints its id |
| `stock count-set COUNT SKU QTY` | enter a counted quantity |
| `stock count-show COUNT` | expected, counted and difference |
| `stock count-list` | every count |
| `stock count-close COUNT` | book the differences |

## Documents

| Command | Does |
|---|---|
| `doc invoice ORDER` | the invoice |
| `doc confirmation ORDER` | the confirmation mail |
| `doc reminder ORDER` | the reminder mail |
| `doc creditnote RETURN` | the credit note of a return |
| `doc statement CUSTOMER` | the statement of account |
| `doc packing ORDER` | the packing slip |
| `doc delivery ORDER` | the delivery note, no amounts |
| `doc labels ORDER [--boxes N]` | address labels for the boxes |
| `doc pick-list --date D` | what to pick for the orders of a day |
| `doc purchase-order SUPPLIER` | what to order, no amounts |
| `doc count-sheet COUNT` | the sheet for a stock count, no amounts |

## Reports

| Command | Does |
|---|---|
| `report sales --from D --to D` | sales per SKU |
| `report vat --from D --to D` | VAT per rate |
| `report top-customers [--limit N]` | customers by gross |
| `report overdue [--date D]` | open invoices |
| `report daily` | sales per day |
| `report aging [--date D]` | open amounts by age |
| `report stock-value` | stock at selling price |
| `report units --from D --to D` | units sold and returned |
| `report movements --from D --to D` | units in and out of stock |
| `report returns --from D --to D` | returned units by reason |
| `report price-changes --from D --to D` | price changes |
| `report categories` | products and stock per category |
| `report purchases --from D --to D` | purchases per supplier |
| `report unsold --from D --to D` | products without sales |
| `report backorders` | products sold beyond stock |

## Export and import

| Command | Does |
|---|---|
| `export json F` | every record into a JSON file |
| `export csv DIR` | `orders.csv` and `order_lines.csv` into a folder |
| `export ledger F` | the journal into a CSV file |
| `import json F` | load a JSON export into an empty database |
