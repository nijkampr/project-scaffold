# Accounting

`export ledger` writes the journal for the accountant as CSV with the columns
`date`, `doc`, `account`, `amount`, `orig_currency` and `orig_amount`.

The journal is in EUR. An entry that comes from a document in another currency also carries `orig_currency` and `orig_amount`.

For an entry from a document in EUR the last two columns are empty.

## Signs

`amount` is in cents. A debit is positive and a credit negative, so the rows
of one document add up to zero. `orig_amount` is in cents of the other
currency and has the same sign. Rows of nothing are left out.

## Row kinds

| Document | `doc` | `date` | Rows (`account`) |
|---|---|---|---|
| Invoice of a confirmed order | `INV-000001` | confirmation date | `receivable`, `sales`, `shipping`, `vat` |
| Payment | `PAY-000001` | payment date | `bank`, `receivable` |
| Credit note | `CN-000001` | return date | `returns`, `vat`, `receivable` |
| Purchase invoice | `PI-000001` | invoice date | `purchases`, `payable` |

`sales` is the net value of the goods and `shipping` the net value of the
shipping line. `vat` covers both. `receivable` is the gross value: a debit on
an invoice and a credit on a payment or credit note.

## Order of the rows

Rows are sorted by date. Within one day they come as invoices, payments,
credit notes and purchase invoices, each by number.

## Dates and periods

The journal has no period: it holds everything on record. The accountant picks
the rows of a month or a year by their `date`.

## What is left out

Cancelled orders and drafts are not in the journal. It is generated anew from
the records at every export, so there is nothing to post or close.
