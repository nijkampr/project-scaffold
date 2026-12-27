# Delivery passes: the sale

A delivery pass makes delivery free for a month (30 days) or a year (365 days). Its price is in
`config/pass_sales.json`.

- A pass runs from the day it was paid to its last day, both included.
- A member buys it on the account page, or in the basket while ordering (`screen` of the sale). The app also sends the
  number of the order it has open, whatever screen the pass was bought on.
- `passes` has one row for each pass. A renewal is no new row here: the checkout hears of it from the renewals.
