# Money

## Amounts

The shop keeps its books in EUR. An amount is a whole number of cents:
`1250` is twelve euro fifty. Columns that hold an amount end in `_cents`.

A percentage is a whole number of basis points, so 21% is `2100`; those
columns end in `_bp`. An exchange rate is a whole number of millionths, in
units of the currency for one euro; those columns end in `_ppm`.

Amounts and rates are integers (cents, millionths); no float is used to compute or store either, and every conversion or percentage rounds half up.

Text such as `12.50` is read by `money.parse_amount`, which refuses a third
decimal instead of rounding it away.

## Lines and totals

A line has a quantity, a unit price without VAT, a discount and a VAT rate.
Its net value is quantity times price, less the discount. Its VAT is the VAT
rate of its net value. Its gross value is the two together.

A conversion or percentage is applied to each line and rounded there; a total is the sum of rounded lines and is never converted or calculated as a whole.

## An example

Three units at EUR 0.35 with 10% off are EUR 1.05 less EUR 0.11, so EUR 0.94
net. At 21% the VAT is EUR 0.20 and the line comes to EUR 1.14.

## Partial returns

Returning a line in parts gives the same credit in total as returning it at
once. Each credit note is the value of everything returned so far less the
value of what was returned before.

## Rates

Rates come from the `[fx]` section of the [configuration](config.md). A record
that was converted keeps the rate it was converted at, so a later change of
the configuration does not change the books. `fx.to_shop` turns an amount into
EUR and `fx.from_shop` turns a EUR amount into another currency.
