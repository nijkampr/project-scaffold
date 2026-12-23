# ledger-service

Books double entries for settlements and publishes what it booked.

- `ledger_service/book.py` writes the entries
- `ledger_service/events/builders.py` builds the events other services read
- `ledger_service/events/intake.py` reads the booking requests of the worker
- `ledger_service/batch.py` books the month end adjustments on the first of a month

Run the tests with `python3 -m unittest discover -s tests -t .`.
