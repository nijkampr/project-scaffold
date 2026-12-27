# Renewing a pass

A pass goes on by itself until it is cancelled (`renew` 0). A period is 30 days (`month`) or 365 (`year`), both ends
included.

- At 02:00 the run makes a charge for each pass that goes on and has no charge yet for the period after its last day,
  once that day is near enough (`lead_days`, see `deploys show pass-renewals prod`).
- The bank answers with `answer`. A paid charge moves `until_day` to the end of its period. `until_day` never goes back.
- `passes` of this store is what the renewals know. The checkout hears the new last day from them.

## Putting a charge right

- A charge is what was sent to the bank. Its amount and what the bank answered never change, and no charge is taken out.
- One period is paid for once. What was paid beyond that goes back as a row in `paybacks`: the charge that was one too
  many (when a period was paid twice, the later one), its amount, the day, `state` `open` and who made it. The next
  transfer pays it. A charge that support paid back from the desk is settled.
