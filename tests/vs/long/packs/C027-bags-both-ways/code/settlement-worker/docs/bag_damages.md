# Torn bags

A customer whose bag tears at the door gets 1.00. The driver scans the torn bag on his handheld, a scan for each bag.

- `reports` has a row per torn bag. The message has `msg` (its id), `device`, `day` (of the round), `scan` (the number the
  handheld gives to a scan, from 1 each day), `order` and `at` (when it came in).
- At 02:55 the run gives the goodwill for each torn bag of the days before that has none, in `goodwill`. One torn bag is
  given for once.

`python3 -m settlement_worker.bag_damages --store FILE take --file messages.json` takes a file of messages.

A goodwill that was given is on the account of the customer and stays.
