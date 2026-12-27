# Selling gift cards

`gift_sales` has a row for every card that was sold: who sold it (`web`, or the shop for one over its counter), who bought
it (`private`, or `company:<name>`), what is on it (`face_cents`) and what was paid for it (`paid_cents`).

- The web shop sends cards by mail. Their codes are `GC-` and six digits, counted by the web shop.
- A shop that sells cards over its counter has them from its own card printer (HB-2581). Their codes are `SC-` and six
  digits. The printer of the shops counts for itself and knows nothing of the web shop.
- A card holds what its face says, whatever was paid for it.
- A payment by bank transfer that fails after the card went out leaves `paid_cents` at 0. The desk takes such a card back.
- A company pays by invoice. What it gets off the price is set on the host (`deploys show gift-sales prod`).

A row of a sale is never changed or removed.

## Who reads it

The books of the cards and the takings, both in ledger-service (`docs/gift_books.md` and `docs/gift_takings.md` there), read
this store and write nothing in it. The lapse run in settlement-worker reads the accounts of the cards, not the sales.
