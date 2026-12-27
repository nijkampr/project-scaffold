# Staff pay

On Tuesday and Friday at 06:00 the open credits go to the people. `payments` has a
row for each person and day. The amounts are those of the credits: this module works out nothing of its
own.

## The store and the log

`payments` holds `staff`, `day` for the day of the transfer and `cents` for the amount that person got that day. There is
at most one row for a person and a day. The module marks each credit it sends as `paid` in the store of the discount room
and writes the day of the transfer in `paid_on`, so the two stores can be laid side by side: a payment is what left for
the bank, the credits say which orders it was for.

Each transfer writes one log line, `transfer sent`, with `day`, the number of `credits` it marked, the number of `people`
and the total in `cents`. It does not write a line for each person; for that there is `payments`.

    python3 -m settlement_worker.staff_pay --store staff_pay.db send --room staff_room.db --day 2026-05-01
