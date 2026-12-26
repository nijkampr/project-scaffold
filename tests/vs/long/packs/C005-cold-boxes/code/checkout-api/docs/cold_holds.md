# Cold holds

Every chilled order goes out in a cold box with a logger in it. A box does a morning round and an afternoon round, so it
is packed twice a day. `cold-holds` takes what the loggers send and decides at night what was too warm.

## Readings

- A logger sends a reading a minute while its box is closed: its number, the box, the temperature in tenths of a degree and
  the time by the clock of the logger (`measured`).
- A reading belongs to the packing the box had when the reading was taken. `at` in the store is that time.
- A reading that comes a second time (the same number) is not taken again.

## Holds

- At 22:00 the judge looks at the packings of the day. A packing that was above the limit for more than 30 minutes in all
  gets a hold. A box that is opened at a door is warm for a few minutes each time, and that is what the 30 allow for.
- The limit is `limit_tenths` in `config/cold_holds.json`, unless the host has a setting of its own (`deploys show
  cold-holds prod`). A packing is judged by the limit that held on its day.
- `hot_from` is the time of the first reading above the limit. The claim on the carrier goes by it.
- Quality probes the goods and releases a hold when they are fine (`release`). They can also hold goods by hand (`hold`),
  for a torn pack or a smell. Such a hold has no minutes and is theirs: the judge does not touch it.
- `number` counts up, one for each hold ever made. Credits, claims and write-offs follow the holds from here: each has its
  own job at night.

## Putting a hold right

A hold is never removed. One that should not have been made is released: `state` `released`, with who or what did it in
`released_by` and the day in `released_on`. One that should have been made is made when it is found, however late: the
customer gets his money and the carrier the claim, by the jobs of the night. A release by quality stays a release, and a
hold of quality's own stays held. A reading that is on the wrong packing is put on the right one, in place, with the time
it was taken in `at`.
