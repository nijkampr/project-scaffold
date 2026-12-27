# Rounds

At the end of a round the van sends one closing message. `intake.take` keeps it in `rounds`: the day, the hall, the plate,
the carrier and the distance in km. A message is taken once, by its `msg`; the gateway sends it again until it hears back.

- A closing message carries two distances. `odo_km` is what the odometer of the van moved, `gps_km` what the handheld of
  the driver measured. The handheld is rougher: it loses the signal in tunnels and counts a walk to a door.
- An odometer distance of 0 is a distance: the van did not leave, and somebody else took the round over.
- `vans` says which carrier has which plate. A round is paid to the carrier the van drove for on the day of the round.

## Putting a round right

A round is put right in place, in `rounds`: there is one row a round, and its `msg` stays. The surcharge takes a round over
when the message comes in and does not look again, so a round that is put right here is put right there as well
(`fuel-surcharge`). Nothing keeps the distances of the handheld but the log lines.

## The closing message

The gateway of the vans sends one message for each round that is finished. Its fields:

| field | what it holds |
| --- | --- |
| `msg` | a number of the gateway, `VM-` and digits, the same when a message is sent again |
| `round` | the number of the round as the hall gave it out, `FR-` and digits |
| `plate` | the plate of the van that drove it |
| `hall` | the hall the round started from, `utrecht` or `tilburg` |
| `at` | when the driver closed the round |
| `odo_km` | whole km by the odometer of the van |
| `gps_km` | whole km by the handheld |
| `stops` | how many stops the round had, for the log only |

The day of a round is the day in `at`. A round that goes over from one van to another is two rounds with two numbers, one
for each van, and each closes its own. A van that did not leave still closes its round, with an odometer that did not move.

## What the log says

`round taken` has the round, the message, the plate, the carrier it was kept under, the hall and both distances as they came
in. `message seen before` is a message the gateway sent again; nothing is kept for it. The lines of the component `positions`
are the handheld reporting each stop, and `gateway` warns when a handheld is slow to answer. None of these change a record.

## The vans

A hand-over is agreed between the planners of two carriers and entered by us, often some days ahead. The row of the carrier a
van leaves is not changed: the newer row says from when the other one holds. Hired vans get their first row on the day they
come. A plate is not used for two vans.

## Questions the halls get

*A round shows no distance.* Look at the round itself first: a van that did not leave has an odometer that did not move, and
the round that took its stops over is under another number. A van that broke down closes its round with what it drove.

*A round shows less than the day before.* Rounds differ in length from day to day. The distance is that of this round, and
the rest of its stops may be on the round of a van that helped out.
