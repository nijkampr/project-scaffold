# tallyshop

The order and bookkeeping service of a small wholesaler. It keeps products,
customers and orders in one SQLite file, writes invoices and mails as text,
takes payments and returns, and hands the accountant a journal.

It needs Python 3.9 or later and nothing outside the standard library.

## Run it

Set `PYTHONPATH` to `src` and call the module. Every call names the database
and the configuration file.

```
export PYTHONPATH=src
python3 -m shop --db shop.db --config examples/shop.ini init
python3 -m shop --db shop.db --config examples/shop.ini product add TEA-1 "Black tea 1 kg" 12.50
python3 -m shop --db shop.db --config examples/shop.ini customer add "Cafe Noord"
python3 -m shop --db shop.db --config examples/shop.ini order new 1 --date 2026-03-02
python3 -m shop --db shop.db --config examples/shop.ini order add 1 TEA-1 4
python3 -m shop --db shop.db --config examples/shop.ini order confirm 1 --date 2026-03-03
python3 -m shop --db shop.db --config examples/shop.ini doc invoice 1
```

The shop never looks at a clock: every date is given on the command line.

## Test it

```
PYTHONPATH=src python3 -m unittest discover -s tests
```

## Read more

Docs are in `docs/`. Read [CONTRIBUTING.md](CONTRIBUTING.md) before changing something.

| Page | About |
|---|---|
| [architecture](docs/architecture.md) | layers, data flow, migrations |
| [money](docs/money.md) | amounts and rounding |
| [data](docs/data.md) | tables, export and import |
| [orders](docs/orders.md) | the life of an order |
| [returns](docs/returns.md) | returns, reasons, payments |
| [documents](docs/documents.md) | invoices, credit notes, statements, mails |
| [reporting](docs/reporting.md) | the reports |
| [accounting](docs/accounting.md) | the journal |
| [catalog](docs/catalog.md) | products, prices, categories |
| [customers](docs/customers.md) | addresses, credit limits, points |
| [purchasing](docs/purchasing.md) | supplier invoices |
| [inventory](docs/inventory.md) | stock |
| [currencies](docs/currencies.md) | orders in another currency |
| [maintenance](docs/maintenance.md) | checks and upkeep |
| [config](docs/config.md) | the configuration file |
| [cli](docs/cli.md) | every command |
| [api](docs/api.md) | the Python functions |
