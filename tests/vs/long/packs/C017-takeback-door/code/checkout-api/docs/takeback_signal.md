# Signal of the handhelds

Where a van has no signal, a handheld has to send more often. `counts` has the number of sendings per handheld and day,
and the drivers' desk picks its rounds for a better antenna by it. It reads the same files as the intake of the
hand-backs.

- Every sending counts, also a second one of the same press. That is what is measured: how often a handheld had to speak.
- The gateway may bring a file a second time. A message number in `seen` is not counted again.

## Who reads the figures

The planner looks at the counts once a week, per handheld and per day. A round with far more sendings than the others has
a stretch where the signal is poor, and the depot then decides whether the handheld of that round gets a second network.
The figures are no record of what was handed over and nothing is paid or booked from them. A handheld that is swapped for
a spare starts its own line. A day without a line means the handheld sent nothing, which is normal for a driver who was
off, and for one whose round had nothing to report. Lines are kept as long as the other stores of the module are kept.
