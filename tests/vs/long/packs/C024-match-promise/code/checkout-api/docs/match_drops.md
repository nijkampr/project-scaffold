# Match drops

What a driver hands over at the door, as his phone sends it. The promise is paid on this and not on what was ordered.

- A message is one stop at one door: the order, the round, the time and the articles that changed hands, each with how
  many of them.
- `handovers` has a row for each article of a message, with the delivery day.
- A round has an id like `R-20260131-A`: the day it starts and a letter. A round is one day's work, whatever the clock says
  while it runs.
- The paybacks take new rows over each hour. A change to a row they have is not taken over: what is put right here is put
  right there too.

## A message of a phone

The phone sends the number of the message, the order, the round the driver is on, the time on its own clock in UTC and the
articles that changed hands. It sends a message again until it hears it arrived, so a second copy adds nothing. An order
can have more than one message, on one day or on two. What is not in any of them was never handed over, whatever the order
says.

## Putting a hand-over right

A row whose day is wrong is changed in place. A command that runs in production has the store and no log lines: what it
needs from those goes with it in a file in this repo.
