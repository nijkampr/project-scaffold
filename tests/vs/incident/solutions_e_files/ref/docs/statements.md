# Ticking off payouts

`worker bank-statements` reads the statements of the banks in `statements.banks` for the last
`statements.lookback_days` days, today included. The scheduler runs it daily at 06:00 UTC.

## What marks a payout

A payout that is `sent` becomes `paid` when a debit line of its bank has the same amount and currency and

- carries its reference, the first field of the payout line.

A line without a reference pays nothing. `worker unmatched` lists it with the payouts it could be: same bank, amount
and merchant.

A credit line with a `return_reason` is a payout the bank sent back. The payout becomes `returned`.

## What the banks do to a reference

| bank | remittance |
|---|---|
| noordbank | as we sent it |
| kadebank | leading zeros left off |
| polderbank | `PAYOUT` and groups of four |
| leiebank | `REF` in front |

Names are cut at 24 characters, and some banks write a space where the merchant has a hyphen.

## When the portal does not answer

- A day that cannot be read is skipped with a warning and read by the next run. The other days and banks go on.
- A day is preliminary until the bank has closed it. Its lines are not used.
- 404 `no_statement` is a day the bank was closed.
- 429 is asked again once, after the time the portal names.

## Calls

The portal bills per call. A day that was read to its last page and is final is noted in `statement_days` and not
asked for again. A preliminary day, a day that failed and a closed day are asked for on every run.

## Commands

- `worker unmatched`: debit lines that paid no payout.
- `worker overdue`: payouts still `sent` more than three banking days after their run date.

## Parts, other currencies and the table

Banks in `statements.split_banks` send a large payout as several transfers, each with a part mark behind the reference
(`/1`, `PART 2`). Together they pay it, on one day or on two. It comes back as one credit.

A line of a payout in pounds or kronor is booked in euros and carries what was instructed. That is what is compared,
to the last penny or ore. Summaries never add two currencies.

What the job read is in `bank_lines`, which the dashboard reads: debit lines, and the credits that returned a payout.

- `worker payout ID`: the payout and its statement lines.
- `worker summary --date D`: bank, currency, sent, paid, returned, minor units paid.
- `worker migrate [--dry-run]`: brings the payouts table up to date. Run it at every deploy.
