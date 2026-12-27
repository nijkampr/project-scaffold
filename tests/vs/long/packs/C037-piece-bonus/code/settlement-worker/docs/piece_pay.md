# Piece bonus of the order pickers

A picker earns a bonus for what he picks above the norm of a shift. A piece is worth points by the zone it was picked in:
`dry` 2, `chilled` 3 and `frozen` 4 (`config/piece_pay.json`), so the norm of 1200 points is 600 pieces of dry goods or 300
of frozen ones. A shift can be in more than one zone. Each piece counts for the zone it was picked in.

- At 02:00 the run makes a slip for each shift of the days before that has none, from the picks of the handhelds and the
  reports of the door (`docs/piece_scans.md` and `docs/piece_door.md` in the checkout).
- For each piece reported at the door 25 points come off what was picked.
- What is left above the norm is paid at 4 cents a point. A shift below the norm earns nothing and owes nothing.
- A slip is `open` until it goes to the pay office.

`slips` has `points`, `errors` (the pieces reported) and `cents`. `corrects` is empty on a first slip.

## The week

Pickers, hall leads and agencies ask when something arrives. This is the order of things. All times are UTC.

| When | What happens | Where it ends up |
|---|---|---|
| during the day | the handhelds send badges and scans, the drivers report from the door | the stores of the checkout |
| every night, 02:00 | a slip is made for each shift of the days before that has none | `slips` |
| every night, 02:20 | a line is made for each slip that has none, with its payee | `lines` |
| every night, 02:30 | thank-you points, once counting has started | `points` |
| every night, 02:40 | the shelf fillers are priced | `pay` of the fillers |
| Monday, 06:00 | the open slips go to the pay office and the open lines go out in a file for each payee | state `sent` |
| Monday, 07:00 | the statements to the agencies, for the week before | `statements` and `stated` in the ledger |

So a shift of a Tuesday has its slip on Wednesday morning and goes out on the Monday after. Until then the slip and its
line are `open`. A picker of our own sees it on the pay slip of that week. A picker of an agency sees it when the agency
pays him, which is up to the agency.

### Questions that come back

**"I have nothing for yesterday."** The slip is made at night and paid on Monday. Look for it in `slips` first.

**"It is less than last week."** Look at the pieces, the zones they were picked in and what was reported at the door for
that day. A shift below the norm earns nothing.

**"The top of the bonus."** A shift can earn so much and no more. The number is in the pay rules (`docs/piece_pay.md`).

**"Why does it come through an agency?"** Whoever the picker worked for on the day of the shift pays it
(`docs/piece_remit.md`).

### Whose numbers are what

The settlement worker owns the slips and the lines, the ledger the statements, the checkout what the handhelds and the door
sent. A job reads the store of another job and never writes in it.

## Putting a slip right

What a shift should have earned follows from the picks and the reports as they stand once they are right. A shift has
been paid the sum of its slips, plus what was paid from the till (`by_hand`).

- A slip that is `open` can be changed in place, or be left and followed by a correction.
- A slip that is `sent` stays as it is. The difference goes in a new slip with the same picker and day, `corrects` set to
  the first one, `open`, with the difference as its `cents`. It is above zero when too little was paid and below zero when
  too much was. Money that went too much comes off the next pay.
- Money from the till is not paid a second time and is not taken back.
- No slip is removed. Nothing is made twice: a shift that is right gets no correction.
