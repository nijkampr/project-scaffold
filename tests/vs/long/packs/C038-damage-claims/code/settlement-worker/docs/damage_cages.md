# Roll cages that come back bent or broken

A carrier that brings a roll cage back bent or broken pays for it under the same contract as for goods
(`docs/damage_claims.md`): the same terms from the same day. `contracts` has the terms of this module. A charge goes by
the contract of the day the cage came back, and the terms of a week do not count for cages: those are for goods only.

- `cages` has each cage that came back in bad shape, with what a new one costs.
- At 02:40 the run makes a charge for each cage of the days before that has none.
- On Monday at 06:00 the open charges go out (`sent`), on an invoice of their own. They are not on the accounts of the books.

## Putting a charge right

- An `open` charge is changed in place.
- A `sent` one is in the books of the carrier and never changes. The difference goes as a new charge, `corrects` naming
  the first.

## Looking a charge up

`cages` has what came back, `charges` what was asked for it. The log has `cage charged` for each charge, with the value of
a new cage and the amount charged, and `cage invoice sent` with the number of charges on the invoice.

A cage is worth far more than the goods of most reports, so the cap is what usually decides a charge. A carrier that
disputes one does so on the invoice, not with a credit note: those are for claims on goods only.
