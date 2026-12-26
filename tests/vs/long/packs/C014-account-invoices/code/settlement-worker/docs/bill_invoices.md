# Monthly invoices

- `accounts` and `lines` are what the checkout sends: the invoice day of each account, and each delivered line with the
  price it had then. A line comes across the night after its delivery and is not sent again.
- At 01:30 the run makes the invoices of that day. An account has one monthly invoice in a calendar month at most.
- A monthly invoice has what was delivered up to the day before it. `since_day` and `upto_day` say which days.
- `invoice_lines` says what each invoice asked for each line.
- An invoice is sent the night it is made. From then on neither it nor its lines change.

## Putting an invoice right

- What a customer still has to pay or gets back after an invoice went out is a row in `adjustments`: the line it is
  about, the amount (below zero when it goes back), and who wrote it. The next invoice of the account has it, apart
  from the new deliveries, and its number goes in `invoice`.
- That holds for a delivery that no invoice had, too, once a later invoice has gone out without it: it does not come by
  itself any more.
- Support writes such rows by hand, with its name in `who`. A line is put right once, however many look at it.
- A line that is on no invoice yet and whose invoice is still to come is put right in place, in `lines`.

## What the log lines say

`line taken over` is a delivery that came across from the checkout, `invoice made` an invoice with the account, the kind,
the days it is over, the number of lines and the total. A total counts the lines and the adjustments that were waiting. An
invoice with a total below zero is a credit: it is paid out by finance and has no reminder. Numbers run on over all
accounts and are not used again, also not when finance makes an invoice anew with another order number of the customer.
