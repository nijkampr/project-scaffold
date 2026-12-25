# Claims on suppliers

A supplier delivers fresh goods with at least `min_days` left (`config/shelf_claims.json`). What comes in with fewer we
claim back at what we paid for it.

- `arrivals` has a row for each delivery a hall booked in, with the number of the supplier's delivery note.
- At 23:30 the run makes a claim for each arrival that had too few days and has none. A claim is sent to the supplier
  from here and is not taken back by us.
- One delivery note is one truck with one product, so a note that has a claim is done.
