# Payments and late fees

- The bank sends what came in as files. Each line waits in `inbox` until `take` has had it: the number of the file and of
  the line, the reference of the bank, the account it came from, the amount and the text of the customer. Every transfer
  has a reference of its own at the bank.
- `open_items` is what was invoiced, sent over by the invoice run. `account` of a payment is the business account.
- A transfer pays every invoice it names. One that names one invoice pays all of it on that one; of several, each gets what
  is still open on it, in the order they are named. What it pays is in `allocations`. A transfer that names none waits
  for finance.
- At 23:00 `remind` sends a reminder for each invoice that went out 14 days ago or more and is not paid, with a late fee
  in `fees` (`fee_cents` in `config/bill_payments.json`). An invoice gets one reminder.
- An `open` fee goes onto the next invoice of the account and is `billed` from then on.

## Putting a payment right

- A transfer that was taken twice gets `state` `double` on the second row, and what that row paid is taken back with a
  row in `allocations` of the same amount below zero.
- Money on the wrong invoice is moved with two rows in `allocations`, one below zero and one above.
- A late fee for an invoice that was paid before the fee was made is no fee. An `open` one is `withdrawn`. A `billed`
  one is on an invoice and stays as it is: it is given back with a row in `fee_credits`, which the next invoice has.
  Support does that by hand too, with its name in `who`. No fee is given back twice.
- A command that runs in production has the store and no log lines. What it needs from those goes with it in a file in
  this repo.

## What finance sees

`file read` says how many lines a file of the bank had, `entry taken` is one of them with its number here, `allocated` is
money put on an invoice and `reminder sent` a reminder with its late fee. The overview of finance adds up `allocations`
for each invoice. What is more than the invoice asked stays on it until finance pays it back, and a transfer that names no
invoice is on none until finance has put it on one, with a row in `allocations` like any other.
