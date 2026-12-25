# Waiting at the hall

A van that has to wait for its boxes is paid for it: the first 15 minutes of a round are free, each minute after that
costs us 40 cents (`free_minutes`, `minute_cents` in `config/route_waits.json`).

- The gate of the hall sends the minutes when the van leaves, a row in `waits` with `source` `van`.
- At 02:40 the run makes a line for each round of the days before that waited too long and has none. It works the way the
  pay for the rounds does (`docs/route_pay.md`): one line a round, from what the store has.
- The lines go to the carrier with the transfer of the Tuesday.
- A line is never changed. The difference is a line of its own for the same round, below zero when it was too much.
