# ID at a pickup point

A customer who fetches goods for adults at a pickup point shows ID at the counter. The till sends a message like a
handheld does at a door, and `counter.take` writes it in `checks`, one row for a pickup.

- A till sends a message again when it does not hear that it arrived: the same number, the same time.
- At 22:10 `python3 -m checkout_api.age_counter --store FILE close --day YYYY-MM-DD` closes the day: a pickup nobody came
  for counts as `refused`.
- A row the desk has put right by hand (`by` is `desk`) stays.
