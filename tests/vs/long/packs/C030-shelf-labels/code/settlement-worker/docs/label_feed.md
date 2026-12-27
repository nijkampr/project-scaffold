# Shelf prices in the app

The app is to show a customer, for the shop he picks, the price the shelf there shows, and from the same moment.

- `changes` is the price list, taken over as the buyers enter it (`docs/label_prices.md`).
- At 22:40 the build adds a row to `feed` for each change that starts by the end of the next day and has none yet.
  `from_at` is the moment from which the app shows it.
- The app is not out yet. The build runs on staging only until the first shop switches the app on.
