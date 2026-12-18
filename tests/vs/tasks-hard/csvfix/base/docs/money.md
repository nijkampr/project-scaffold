# Money

`money.parse_cents(text)` turns the text of an amount into whole cents.

- Spaces around the text are ignored.
- The decimal mark is a dot. A comma counts as the decimal mark only when the text has no dot, so `12,5` is 1250 cents and `1,234.5` is not accepted.
- More than two decimals are rounded half up: `0.125` is 13 cents.
- Anything that is not a plain non-negative number (empty, a minus sign, letters, a currency sign) raises a `ValueError` whose message starts with `amount`.
