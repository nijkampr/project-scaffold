# Receipts

At 03:20 every order delivered before that day gets a receipt. On Monday and Wednesday at 07:00 the open ones are sent.

- The receipt goes to the invoice address the customer gave (`bill_door` of the order). A customer who gave none has it at
  the address of the order: the one he asked for last, among his changes that came in before the list of the hall that has
  the order was made.
- One receipt counts for an order: the last one in its chain of `corrects`.

## Putting a receipt right

A receipt is never removed. An `open` one may be changed in place, or be followed by a new one that names it in `corrects`.
A `sent` one never changes: the new one names it in `corrects`.
