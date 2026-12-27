# Where the piece bonus goes

A picker of our own is paid by our payroll. A picker from a temp agency is paid by the agency, and we pay the agency. Each
slip of `docs/piece_pay.md` gets a line in `lines` with its `payee`: `payroll`, or the name of the agency.

- `pickers` has everybody who picks, and `agency` for who came through one.
- At 02:20 the run makes a line for each slip that has none. It reads the slips from the store of the pay.
- On Monday at 06:00 the open lines go out, a file for each payee.
- HR sends what it knows about the pickers (`feed.py`).

## Putting a line right

A shift belongs to whoever the picker worked for on that day. The lines of one slip add up to the cents of the slip, on
that payee, and to nothing on any other.

- A line that is `open` can be changed in place, payee and cents.
- A line that was `sent` stays. What went to the wrong payee is taken back by a new line to him with the amount below zero
  and `takes_back` set, and the right payee gets a new line. A wrong amount to the right payee is set right by a line for
  the difference.
- No line is removed.
- When an open slip is changed, its line, if it has one, has to be changed as well: nothing does that by itself. A new
  slip gets its line in the night.
