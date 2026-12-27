# What the carriers get for kept hours

A carrier drives the standing orders of its hall (`utrecht`: veldhof, `tilburg`: brandts) and gets 0.40 of each weekly
fee for a kept hour, and pays it back when the fee goes back.

- `entries`: `share` for a charge, `back` for one that was dropped or credited. `day` puts an entry on the invoice of its
  month, `booked` is the day it was written. At 03:20 the job books what is new.
- On the first of a month the invoice of the month before goes out (`invoices`), once. What has that month and is booked
  later is on no invoice.
