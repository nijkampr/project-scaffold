# Upkeep

## Checking the books

`maintenance verify` changes nothing and prints one line for every problem, or
`The books are fine.` It checks that

- the stored daily summary matches the records
- no order is paid more than its total, or has payments while not confirmed
- no line has more returned than sold, line numbers have no gap and confirmed
  orders have their dates
- the stock movements match the confirmed orders, the restocked returns and the
  receipts
- every supplier invoice has lines and every product price is the last one in
  its history
- every order has an audit entry

## Rebuilding the summary

`maintenance rebuild` recomputes the daily summary from the orders and returns.

## Old drafts

`maintenance purge --before D` cancels every draft dated before D. Nothing is
deleted: the order and its audit trail stay.

## Record counts

`maintenance stats` prints the schema version of the database and the number of
records of each kind.
