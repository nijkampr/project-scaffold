# Staff list

Who may have the staff discount.

- HR sends a notice when somebody joins or leaves, and `notice` takes it. A leaver notice comes at the close of the
  last day.
- `staff` has one row for each person: the shop, `state` (`active` or `left`), `last_day` (the last day somebody is
  employed, empty while no end is known) and `changed_on`, the day of the last notice that changed the row.
- `state` says `left` once a leaver notice is in, which does not say that the last day is over. Somebody is on the staff
  up to and including `last_day`, whatever `state` says.

## Putting a row right

A row is changed in place by a command or a script. A notice is not kept by the module; what it said is in the log
lines.

## Running it and what it logs

    python3 -m checkout_api.staff_list --store staff_list.db notice --message '{...}'

A notice has the keys `staff`, `kind` (`joins` or `leaves`), `shop` and `at`. Every notice that is taken writes one log
line, `notice taken`, with all the keys of the message as they came in, so what HR sent can be read back from the log
for as long as the logs are kept.

The list says nothing about money. `staff_prices` asks it for one thing, whether somebody is on the staff when an order
of theirs is placed, and passes the answer on with the order. An order is priced once, so a later change of the list
does not reach it by itself: what was passed on wrongly is put right in the stores it went to (`staff_prices.md`).
