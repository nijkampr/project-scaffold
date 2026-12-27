# Shelf fillers

A filler puts the cases of a delivery on the shelves of one zone and is paid by the case, more in the cold
(`config/piece_fill.json`).

- A filler works one zone for the whole shift: the pass for the cold rooms is for one zone and is handed out at the start.
  The first badge of a day is at the gate of that zone, and it is the shift.
- On his rounds a filler walks through the gates of other zones to fetch pallets, and every gate takes his badge. Those
  taps are not a move: they change nothing. The order pickers are another matter, see `docs/piece_scans.md` in the checkout.
- At 02:40 the run prices each shift of the days before that has no row in `pay`, all its cases at the rate of its zone.
