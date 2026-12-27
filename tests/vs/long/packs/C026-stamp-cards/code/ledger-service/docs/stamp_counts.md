# Counting stamps

The buyers of the shops want to know each morning how much came in. `movements` has every buy as it arrives, with the day it was
sold in `sold_on` and the moment it arrived in `at`.

- At 23:40 the count of the day is made: the stamps of what arrived that day, whenever it was sold.
- A count is what had come in by then. It is never redone, and a buy that arrives later is in the count of the day it arrives.

## The tables

The store is `stamp_counts.db`. `movements` keeps the order of arrival in `seq`, and `counts` has one row per day with the
number of stamps. The buyers read `counts` in the morning. The log lines of the job are under `stamp-counts`.
