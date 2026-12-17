# Multi-parcel discount

Status: not built yet. The owner's rule:

1. An order with three or more parcels gets a discount on the third parcel and on every parcel after it. Parcels count in the order they are listed. Parcels 1 and 2 never get a discount.
2. The discount is 15 percent of the price of that parcel: the price from `quote.price_cents`, with the express surcharge in it.
3. Round the discount to whole cents, half up (`rules.md`).
4. The discount never brings a parcel below the minimum charge (`rates.md`). If 15 percent would, the discount is only as large as it can be.
5. On the invoice the discount is a line of its own, right after the line of the parcel it belongs to. Its desc is `Discount parcel 3` (the number of the parcel) and its cents are the discount as a negative number. The parcel's own line keeps the full price.
6. `total_cents` is the sum of all lines, discount lines included. Labels and `quote.price_cents` do not change: they show and return the full price.
