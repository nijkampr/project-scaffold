# toolhire

The counter software of a small tool and equipment rental shop: tools in groups, customers, rentals, late fees, payments and exports.
Python 3.9 or later, standard library only, one SQLite file.

```bash
PYTHONPATH=src python3 -m toolhire --db shop.db --config examples/shop.ini init
PYTHONPATH=src python3 -m toolhire --db shop.db group add drills
```

Docs: [rules](docs/rules.md), [commands](docs/cli.md), [pricing](docs/pricing.md), [database](docs/database.md),
[settings](docs/config.md), [exports](docs/export.md), [architecture](docs/architecture.md).

Back office: [parts and ordering](docs/parts.md), [roster](docs/roster.md), [till](docs/till.md), [tool care](docs/tool-care.md),
[driving](docs/delivery.md), [counter](docs/counter.md), [office](docs/office.md).
