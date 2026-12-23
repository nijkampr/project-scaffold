# Commands

All take `--db FILE` and `--config FILE` before the command. Dates are typed as year-month-day.

## Setup

- `init`: make the database, or bring it up to date.
- `group add NAME`: a tool group.
- `tool add CODE NAME --group G --day AMOUNT --week AMOUNT --value AMOUNT`: a tool. The value is what a new one costs.
- `tool list [--group G]`: the tools in use.
- `tool retire CODE`: a tool that is not rented out any more.
- `closed add DATE NOTE`, `closed list`: days the shop is closed.

## Customers

- `customer add NAME [--street S] [--town T] [--email E] [--phone P]`: prints the number.
- `customer list`, `customer show CUSTOMER`.
- `customer block CUSTOMER`, `customer unblock CUSTOMER`: a blocked customer gets no new rental.

## Rentals

- `rental out CUSTOMER TOOL --date D --days N`: prints the number of the rental. The due day is the last day of the rental.
- `rental return RENTAL --date D`: price, late fee and what is still to pay.
- `rental show RENTAL`, `rental open`.
- `pay RENTAL AMOUNT --date D`: at most what is still owed.

## Reports and data

- `report revenue --from D --to D`: money received.
- `report open-amounts`: returned rentals that are not paid in full.
- `report stock`: tools per group and how many are out.
- `audit list [--entity E]`.
- `export json FILE`, `export csv FOLDER`, `import json FILE` (into an empty database).
