# Short picks

A picker walks to a bin for each line of an order and scans what he takes. When there is less than the line asks, the
line says so: `wanted` and `picked`. A second line of the same goods on one order is a line of its own, for another bag.
`after` is empty unless the handheld sends a line as going on from an earlier one.

- At 12:30 a refund is made for what an order line did not get, for the lines picked by then, at the price in `prices`.
  What is picked later in the day is in the next day's run.
- On Tuesday and Friday at 18:00 the open refunds are sent to the bank. Nothing more is picked for an order whose bag has gone out.

## The tables

- `prices`: what a piece of an article costs the customer, in cents.
- `picks`: one row for each time a picker is sent to a bin, with the order, the article, the bin and the two numbers.
  The id is the number of the handheld.
- `refunds`: `pick` is the line it is for, `cents` the amount, `state` `open`, `sent` or `withdrawn`, `made_on` the day
  it was made and `sent_on` the day it went to the bank.
- `forgiven`: what turned out too much in a refund that had been sent, at most one row for a refund.

## The morning

The pickers start at 05:00 with the orders that came in late, and go round again at the end of the day for the orders of
the day. A bag that is short still goes out, with a slip in it that
says what is not there. The customer is told on the slip that the money comes back; the run makes the row, the bank
file takes it along. Customer service reads `refunds` to answer the phone, and buying reads `picks` to find the bins
where pickers came up with less than they were sent for.

## The bank file

The send of Tuesday and Friday takes every open refund with it, whatever day it was made. The bank books them on the
accounts the orders were paid from. A refund cannot be called back from the bank once the file is there; an account
that is closed sends it back after a week or so, and customer service pays that one by hand, without a row here.

## Putting a refund right

- A refund that is `open` is changed in place. One that should not be there at all gets the state `withdrawn`; an open
  refund is never of nothing.
- One that was `sent` is on the customer's account: the row stays as it is. What he got too much is not asked back, it is
  a row in `forgiven` for that refund.
