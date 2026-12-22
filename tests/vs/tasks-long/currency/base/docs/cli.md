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
| `audit show ORDER` | the audit entries of an order, one `SEQ ACTION name=value ...` per line |

## Products and customers

| Command | Does |
|---|---|
| `product add SKU NAME PRICE [--category NAME] [--reorder-level N]` | add a product, prints the SKU |
| `product price SKU PRICE` | change the price |
| `customer add NAME [--limit AMT]` | add a customer, prints the id |
| `customer points CUSTOMER` | prints the loyalty points |

## Orders

| Command | Does |
|---|---|
| `order new CUSTOMER --date D` | make a draft, prints the order id |
| `order add ORDER SKU QTY` | add a line, prints the line number |
| `order discount ORDER LINE PERCENT` | set the discount of a line |
| `order confirm ORDER --date D` | confirm a draft |
| `order cancel ORDER` | cancel |
| `order copy ORDER --date D` | new draft from an order, prints the id |
| `order show ORDER` | print the order |
| `pay ORDER AMOUNT --date D` | book a payment, prints what is open |
| `return ORDER LINE QTY --date D` | take goods back, prints the return id |

## Documents

| Command | Does |
|---|---|
| `doc invoice ORDER` | the invoice |
| `doc confirmation ORDER` | the confirmation mail |
| `doc reminder ORDER` | the reminder mail |
| `doc creditnote RETURN` | the credit note of a return |
| `doc statement CUSTOMER` | the statement of account |
| `doc packing ORDER` | the packing slip |

## Reports

| Command | Does |
|---|---|
| `report sales --from D --to D` | sales per SKU |
| `report vat --from D --to D` | VAT per rate |
| `report top-customers [--limit N]` | customers by gross |
| `report overdue [--date D]` | open invoices |
| `report daily` | sales per day |
| `report aging [--date D]` | open amounts by age |

## Export and import

| Command | Does |
|---|---|
| `export json F` | every record into a JSON file |
| `export csv DIR` | `orders.csv` and `order_lines.csv` into a folder |
| `export ledger F` | the journal into a CSV file |
| `import json F` | load a JSON export into an empty database |

Supplier invoices and stock are entered through the [API](api.md).
