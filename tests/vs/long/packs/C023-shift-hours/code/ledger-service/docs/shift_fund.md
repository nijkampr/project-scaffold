# The sector fund

Carriers that are in the fund of the transport sector pay a share of each line of driver pay into it.

- `config/shift_fund.json` has the carriers and the share, per mille.
- At 05:45 the run books a contribution for each line of those carriers that has none. It works the way the carrier
  accounts do (`docs/shift_books.md`): every line once, a correction as well, below zero when the line is.
- The fund gets what is booked at the end of the quarter. A contribution is not changed.

## The quarter

The sector fund asks for one sum a carrier and, if it has questions, for the list behind it: the reference of the line, the
driver, the day of the work and the cents. That is what `contributions` holds. The share is taken off each line on its own
and cut to whole cents, so the sum of the contributions can be a few cents under the share of the sum of the lines. The fund
knows and accepts that.

A carrier joins or leaves by `config/shift_fund.json`. Lines booked while a carrier was not in the list stay without a
contribution; nobody goes back for them. Meal money is not wages for the fund and gives no contribution.
