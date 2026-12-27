# Claims on the carriers

A carrier that brings an order with something broken pays for it, as far as its contract says. `contracts` has the terms
of each carrier and from which day of delivery they hold. A claim goes by the contract of the day the order was delivered.

| Term | Is |
|---|---|
| `cap_cents` | the most a carrier pays for one report |

- `damages` has what the refunds send for each report: the order, the carrier, the day of the delivery, what the customer
  paid for the damaged pieces (`value_cents`) and whether the report came in time (`in_time`).
- A report is in time when it is made up to and including the second day after the day of the delivery. Days are calendar
  days in UTC, whatever the hour.
- At 02:30 the run makes a claim for each report of the days before that is in time and has none.
- On Monday at 06:00 the open claims go to the carriers (`sent`).
- A claim that somebody enters by hand has a name in `who` and counts like one of the run.

## Putting a claim right

- An `open` claim is changed in place.
- A claim that was `sent` is in the books of the carrier, so its row never changes. What is wrong on it goes as a new claim
  with the difference, `corrects` naming the first. A difference below nothing is a claim below nothing.
- What a report is claimed for is the sum of its claims, so a report is never claimed twice.
- A report that should have been claimed and was not gets a claim, `open`.

## Looking a claim up

The log has `damage taken` when the refunds send a report, `claim made` for each claim of the night, with the value and
the amount claimed, and `claims sent` with how many went and how much. `python3 -m settlement_worker.damage_claims
--store FILE open` lists what has not gone out yet: claim, report, carrier and cents.

Finance usually asks by order. `damages` has the order, its claims point at the report. A carrier usually asks by claim
number, which is what is on its own list. The two meet in `claims.report`.

A claim of nothing is not an error by itself: see the limit of a week above. A report without any claim is either too
late, or not yet due: a report of today is claimed tonight at the earliest.
