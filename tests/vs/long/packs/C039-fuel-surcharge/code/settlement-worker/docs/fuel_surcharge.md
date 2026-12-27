# Surcharge

At 02:40 `python3 -m settlement_worker.fuel_surcharge --store STORE run --day D` makes a line in `lines` for every round
before D that has none. A round comes over from the rounds when its message is in, with its carrier and distance.

The line is the distance of the round times a rate in cents a km. The rate follows from the contract of the carrier that
holds on the day of the round, and the price of the week of that day:

- `contracts` has a row for each contract of a carrier with the day it starts. The latest one that has started holds.
- `bands` has the steps of a contract. `upto_milli` is the highest price its rate holds for, in thousandths of a euro a
  litre: the rate of a band holds for every price above the band under it, up to and including its own `upto_milli`.
- A rate can be below zero: under the price the contract was made at, the carrier gets less than the round pay, and the
  difference is money that comes to us.

A week without a price yet makes no line; the next night tries again.

## Putting a line right

There is one line a round and it says what that round is worth. It is put right in place, together with the round it came
from in `rounds`, also when its week is on a statement: the statement keeps what it said, and the difference goes to the
carrier as an adjustment (`fuel-statements`). The statements and the books take a line over when it is made and do not
look again, so what is changed here is changed there by the rules of those pages.

## The records

| table | what is in it |
| --- | --- |
| `contracts` | a contract of a carrier, its number and the day it starts |
| `bands` | the steps of each contract, the highest price of a step and the cents a km |
| `prices` | the figure of each week, in thousandths of a euro a litre |
| `rounds` | the rounds as they came over, with carrier and distance |
| `lines` | the line of each round: carrier, day, hall, km, rate and cents |

The number of a line has the digits of the number of its round. `cents` is always `km` times `cents_km`, so a round of no
distance has a line of nothing, and a rebate shows as a rate and an amount below zero.

## What the log says

`line made` has the line, its round, the carrier, the distance, the rate and the amount, as the line was made. `no price yet`
is a warning for a round of a week without a figure; it needs nothing done, the next night makes the line.

## When the run did not happen

The run takes every round before its day that has no line, so a night that is missed is made up by the next one. A round is
never given a second line: `round` is unique in `lines`.

## What the contracts say about diesel

This is what the company agrees with a carrier about the surcharge. The rounds are paid by the round pay and are not part of
this; the surcharge comes on top and is kept apart from it on the statement.

- The surcharge is for the distance a van of the carrier drives on our rounds. The rate a km follows the price of diesel of
  that week, in steps.
- The steps are those of the contract that runs on the day of the round. A new contract starts on a Monday or any other day
  named in it, and does not reach back.
- Under the base price of a contract the rate turns round: the carrier owes us a few cents a km, which comes off what it is
  sent. A week can end with a line of rebates and no surcharge at all.
- Some contracts cap what is transferred for a week. A cap is a limit on the money we send, not on what is earned: what the
  carrier has filled on the cards of the company is part of what it earned and is taken off first.
- A carrier that uses the cards of the company gets no bill for the diesel: it is taken off its surcharge of the same week.
- A van belongs to one carrier on any day. What it drives and what it fills that day is for that carrier.
- A statement is not changed after it is made. A difference found later is paid or taken back with a next statement, and the
  carrier can see for which week it is.

Questions of a carrier go to the desk, which answers from the records and these pages.

## Questions the desk gets

*Why is my rate lower than last week?* The figure of the week went down, or the week falls under another contract. The line
has the rate, `prices` has the figure and `bands` the steps, so the desk can show how one follows from the other.

*Why is there a line below zero?* The price of that week is under the base price of the contract. It is not a mistake and it
is not a fine: the round pay was made at the base price.

*Why is there no line for a round of today?* Lines are made at night for the days before. A round of a week without a figure
waits for the figure.

*Why does the line not have the km I counted?* The distance is what came in with the closing message of the van. Carriers
often count from their own yard; what we pay for is the round.

*Why is a round on another statement than I expected?* A round is of the week of its day, and of the carrier that had the
van that day. A round handed over to another van is a round of that other van.
