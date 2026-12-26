# Business accounts

Offices and restaurants that order on account. They get one invoice a month (`docs/bill_invoices.md` in
settlement-worker) on their invoice day, a day of the month from 1 to 28.

- `accounts` has each account. The shop makes one with `open`.
- The invoice jobs keep a copy of the invoice day, which follows the checkout within the hour.

## What support sees

The portal shows an account its own orders, invoices and what it paid, and nothing of another. Support looks up an account
by its number, `BA-` and four digits, which is on every invoice. The name is what the customer gave when the account was
made and may be shared by two, so go by the number. An account that is opened today orders tomorrow. Its first invoice
comes on the first invoice day after that with something delivered before it, and an invoice day without a delivery makes
no invoice at all, so a quiet month is no sign that the job did not run.
