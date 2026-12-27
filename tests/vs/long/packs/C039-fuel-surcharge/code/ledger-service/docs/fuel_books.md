# Books of the halls

At 03:10 `python3 -m ledger_service.fuel_books --store STORE book --day D` books what came in from the surcharge and has
no entry yet. `incoming` has each line as it was made, `entries` one entry for each.

The books are kept from the side of the company: money that goes out is below zero, money that comes in is above it. A
surcharge of 3.20 to a carrier is an entry of -320. A line with less than nothing in it is money the carrier owes us.

## Putting an entry right

An entry is never changed or taken out, and `incoming` stays as it came. The difference is booked as a new entry of kind
`correction`, with the same `ref` and `hall` and in `corrects` the id of the entry it corrects. What the entries of one
`ref` add up to is what that line cost.

## Halls

Each round starts from a hall, and the surcharge of the round is a cost of that hall. The hall comes over with the line. A
hall sees its own entries; the sum over a month is what the figures show as the cost of diesel surcharge of that hall.

## The records

| table | what is in it |
| --- | --- |
| `incoming` | a line as it came over: its number, its round, the hall, the cents and the day of the round |
| `entries` | the books: number, the line it is about, hall, kind, cents, the day it was booked and what it corrects |

The kinds are `cost` for the entry of a line and `correction` for a difference booked later. `entry booked` in the log has the
number, the line, the hall and the cents. `feed is slow, asked again` is the books waiting for the surcharge and needs
nothing done.

## Questions the halls get

*Why is there an entry above zero?* It is money that comes in: a rebate, or a correction that takes back part of a cost.

*Why does the entry not change when the line was wrong?* The books are never edited. A correction is booked beside it, and
the two together say what the line cost. A hall that looks at one entry alone sees half of it.

*Why is the day of the entry later than the day of the round?* An entry has the day it was booked. A line is booked the
night after it is made.
