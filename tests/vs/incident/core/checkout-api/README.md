# checkout-api

Takes orders, calls the payment provider and receives its webhooks.

- `checkout_api/orders.py` holds the order states
- `checkout_api/provider.py` talks to the provider
- `checkout_api/webhooks.py` receives the provider's calls
- `checkout_api/events/intake.py` reads the events of the other services
- `checkout_api/sweeper.py` lists orders that are not complete yet

Run the tests with `python3 -m unittest discover -s tests -t .`.
