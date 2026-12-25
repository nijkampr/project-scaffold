# Paying the growers

Growers bring their crates to a hall, where each delivery is weighed on a receiving scale. We pay by that weight, at the
price of a kilo agreed for the week.

- `deliveries` has each one with the hall, the number of the scale, the grams and the price.
- `checks` is what the morning check found, taken over from the scales: how many grams a scale read too much (below
  zero: too little). It counts for what is weighed on that scale after it. The receiving scales are checked as the
  picking scales are, and the same is taken off.
- At 02:30 every delivery of the days before that is not paid gets its payment, with the grams after the check.

## Putting a payment right

A payment that was made is on the grower's account and stays. A difference is settled with the next delivery, by the
buyer of the hall.
