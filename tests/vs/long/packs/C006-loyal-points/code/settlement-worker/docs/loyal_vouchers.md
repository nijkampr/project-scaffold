# Money-off vouchers

The vouchers that head office mails out. A voucher can be used until a year after its date, then it lapses. At 01:40 the run
lapses the open vouchers that are a year old.

- `kind` is `mail` for one we mailed. `day` is the date printed on it, `added_on` the night it was written here: the day after
  it was made, as a rule.
- `state` is `open`, `used` or `lapsed`. A voucher that was used stays used.

## Putting a voucher right

A voucher that lapsed and should not have goes back to `open` by a command. One that was used is left alone.
