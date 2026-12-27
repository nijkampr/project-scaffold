# Cards

Some carriers fill up on cards of the company. The card firm sends a file each day; `intake.take` keeps each fill in
`fills`, once. A fill belongs to a plate, and to the carrier that van drove for on the day of the fill, the way a round
does. The carrier gets the fill taken off the surcharge of that week (`fuel-statements`).

The statements take a fill over when it comes in and do not look again.

## Putting a fill right

A fill is put right in place, in `fills`. When it is on a statement the statement stays, and the difference goes to the
carriers as adjustments (`fuel-statements`); when it is on none yet, the copy of the statements is changed like it.

## The file of the card firm

The card firm is the one that runs the pumps we have an agreement with. It reports each fill with a number of its own, the
plate, the day, the amount in cents and the litres in millilitres. The same fill can be in two files, for instance when the
firm sends a day again; the number tells, and the second one is not kept. `fill taken` in the log is a fill that was kept,
and `card file taken` is the sum of the day as the file had it.

Only the carriers that asked for cards have them. A carrier without cards never has a fill, and nothing is taken off its
surcharge.
