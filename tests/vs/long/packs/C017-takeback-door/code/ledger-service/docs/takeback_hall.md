# Scans in the hall

When a van is back, the hall scans what it brings: what customers handed to the driver, and what could not be delivered.

| Field | Is |
|---|---|
| `msg` | the number of the message |
| `scanner`, `press` | the scanner, and the count of the pull of its trigger: each scanner counts up for as long as it lives |
| `order`, `sku`, `qty` | what it is, and how many single things |
| `day`, `at` | the day of the round, and when we received it |

- The gateway hands the messages to `take` in a file. `scans` has a row for each thing that was scanned. A scan that
  arrives twice is taken once.

## What the others get

The stock keeper gets each scan with its id.

## In the hall

A van that is back is unloaded on the bay. One person takes the things out of the crate and scans them, a second sorts
them onto the trolleys. A thing whose label cannot be read is typed in by its number on the screen of the scanner. The
hall does not judge what a thing is like: that was for the driver to say at the door, and the sort goes by his word. What
is found broken in the hall that no driver spoke of is put aside for the shift lead, who writes it on the list of the day.
Scanners are charged on the rack by the bay and handed out per shift.
