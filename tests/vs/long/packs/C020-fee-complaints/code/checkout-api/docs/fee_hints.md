# The mail about a free delivery

At 18:00 a customer whose basket is up to 5.00 short of a free delivery gets one mail. `baskets` is the basket as it was
when he ordered. The mail is a nudge and no promise: what decides is the basket at closing (`docs/fee_close.md`), and
nothing is sent twice. `free_from_cents` in `config/fee_hints.json` is where free delivery starts, 0 is off.
