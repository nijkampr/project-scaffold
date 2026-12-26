# Cold claims

What got too warm on the way is claimed from the carrier, at what the goods cost us (`goods`). `cold-claims` keeps the claims.

- `legs` has who was to drive the box of an order, one line per carrier in the order of planning, with the scans of the
  driver: `picked_up` and `handed_over`. A line whose driver never scanned it was not driven.
- The carrier who had the box when it got warm (`hot_from` of the hold) answers for it. A hold by hand has no such time:
  the carrier who delivered answers for it.
- At 02:40 the run makes a claim for each hold of the days before that has none. For a released hold it cancels the open
  claim, or books a `withdrawal` with the same amount below zero for one that was sent.
- On Monday at 10:00 the open lines go to the carriers (`sent`).

## Putting a claim right

An open claim that names the wrong carrier or amount is changed in place. A claim that was sent is never changed: it gets a
`withdrawal` for that carrier, and the right one gets a claim of its own. A claim in state `settled` was agreed with the
carrier by hand and stays, whatever it says.
