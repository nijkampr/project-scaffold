# The books of the business accounts

- `incoming` is what the invoice run sends: each invoice with its account, amount and day. `booked` says the books have
  had it.
- `entries` is the books. Each invoice that an account has to pay is in them once, under its number in `ref`.
- At 03:10 the job books what came in.

## Putting an entry right

- What is missing is added, by the job or by a repair, with the month of the invoice.
- An entry that says something else than its invoice gets a correction: a new entry with the difference, the number of
  the invoice in `ref` and the id of the wrong one in `corrects`. No row is taken out.

## The end of a month

Finance reads the books of a month in the first week of the next one, account by account, and lays the total next to what
the invoices of that month ask. A difference is looked into before the month is signed off. The books do not know what was
paid: that is in the store of the payments, and finance lays the two next to each other by the number of the invoice.
