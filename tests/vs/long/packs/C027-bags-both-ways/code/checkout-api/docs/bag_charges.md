# Bag charges

A customer pays for the bags his order is packed in. A paper bag is sold. A cool bag is lent: it costs the same way, and the
money comes back when he hands it to a driver (`docs/bag_handins.md`, and the credits of the settlement worker).

- The benches of the halls send a packing list for each order: `msg`, `order`, `customer`, `hall`, `bags` (how many of each
  kind) and `at`. The halls pack what the postcode and the goods ask of them, and each sends a list for what it packed.
- A list makes one charge for each kind of bag on it, in `charges`, at the price of the day the list came. The price of a
  bag is `cents` in `config/bag_charges.json`, unless the host has a setting of its own (`deploys show bag-charges prod`).
- The checkout sends a `cancel` message for an order that is called off. Nothing is owed for the bags of such an order,
  whenever the message comes. An order can be cancelled until the hall starts on it, so a cancelled one gets no list.
- On Monday and Thursday at 06:00 the open charges go along with the payments: `collected`.

`python3 -m checkout_api.bag_charges --store FILE take --file messages.json` takes a file of messages, each with a `type`
of `packed` or `cancel`, the way the service hands them over one by one.

## Putting a charge right

- A charge is never taken out of the store. One that is `open` and should not be there is `dropped`, or has its `cents`
  changed.
- One that was `collected` is what the customer paid, so its row stays. Money that goes back is a row in `repayments`,
  with the charge, the amount, the day and who did it.
- A charge that is missing is made now, `open`, at the price of the day its list came.
- A charge with a row in `repayments` is settled: support gave it back, and nobody is paid it again.
- The books of the halls take over new charges and repayments by themselves in the night after, each of them once.
- The books are told nothing else: a charge that is `dropped`, or has its `cents` changed, keeps its entries as they are,
  and no entry is booked for that, by a run or by hand. The quarter's figures take the difference from this store.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a file
  in the repo. Log lines are thrown away after two weeks.
