# settlement-worker

Consumes payment events, settles them with the ledger and pays out to merchants. Refunds go through here too.

- `settlement_worker/consumer.py` takes one event at a time off the queue
- `settlement_worker/events/parse.py` turns a raw event into a checked record
- `settlement_worker/settle.py` and `refund.py` hold the state changes
- `settlement_worker/reconcile.py` runs at night

Run the tests with `python3 -m unittest discover -s tests -t .`.
