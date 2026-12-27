# Weekly price

On Monday at 06:00 the figure of the week comes in: euro a litre of diesel at the pump, kept in thousandths (1.683 is 1683).
`intake.take` keeps it in `prices`, one row a week. The surcharge takes the figure over and prices every round of that week
with it, Monday to Sunday.

## Where the figure goes

`prices` has one row a week with the Monday, the price in thousandths and where it came from, `desk` or `ministry`. The
surcharge gets the price of a week when the figure comes in. The log line `price taken` has the week, the price and the
source.

The figure of a week holds from the Monday to the Sunday. A round early on Monday, before the figure is in, is priced by the
night run after its day, which is later than that, so there is no week in which a round is priced by the figure of the week
before. When the figure of a week is corrected by the source, the new one replaces the old one here; lines that were made
already keep the rate they have.

## Why one figure a week

Carriers asked for a figure they can check themselves and that does not move under their feet while they plan. A week is
short enough to follow the pump and long enough to make a statement about. Litres, the cards of the company and the pump a
van happens to use play no part in the surcharge: it is paid for the distance, at the rate that goes with the figure.
