# Kept hours

A standing order has its hour: nobody else is offered that place.

- `kept` has a row for each delivery of the coming two weeks: `held`, or `free` while the customer is away, when the hour
  can be offered to others.
- At 02:40 the job adds the days that come into view and brings the states in line with the pauses.

## Putting a kept hour right

`state` is changed in place, for today and later: `free` for a day the customer is away, `held` for every other. Days
that are over are left as they are.
