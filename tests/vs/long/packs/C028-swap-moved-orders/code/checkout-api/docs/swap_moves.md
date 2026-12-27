# Changes of address

A customer can change where an order goes after placing it, also to an address that another hall serves.

- The app sends a change with the moment the customer asked (`asked_at`); `inbox` has what came in. Every ten minutes
  `apply` takes the changes that came in and writes a row in `moves` for each. The order goes where the customer asked for
  last.
- A change that comes in after the hall that has the order made its list is too late (`late`): the order goes where it was
  going. When the halls make their lists is in `docs/swap_parcels.md`.
- `areas` says which zone and hall the start of a postcode has. A change is priced with the areas as they stand when it
  comes in. An order that was not changed keeps the zone it paid.
- `orders` keeps what was ordered (`ordered_door`, `ordered_zone`, `ordered_hall`, `paid_cents`) beside where it goes now
  (`door`, `zone`, `hall`), and the invoice address (`bill_door`) when the customer gave one.

## Putting a change right

A row in `moves` stays. Its `state`, `zone` and `hall` may be put right. In `orders`, the address, zone and hall of an
order that is still to be delivered, today included, have to say where it should go. An order of a day gone by may keep
what it said or be put right.
