# The share of the shops

When a stand-in is dearer than what was ordered, the customer does not pay the difference: the shop of the order does. What an
offer takes off a line is paid by head office, so a share goes by the list price of the packs, `cents_each`, whatever the
customer paid for them.

- `picks` is the copy of the picks of the checkout, `deliveries` which orders went out.
- The share is what the stand-in is worth, `sub_qty` times `sub_cents`, less `short` times `cents_each`, when that is above zero.
  A shop pays a share only for what was sold to a customer: not for a stand-in that was not allowed (`ok`). What a customer
  hands back at the door afterwards changes nothing in the share.
- At 23:00 the run books the shares of the orders that were delivered, one entry a pick, in `entries`. `cents` is what the shop
  pays.
- On Monday at 07:00 every shop gets a statement of the week before, Monday to Sunday, and the money moves.

## Putting a share right

- An entry of a week that has its statement stays as it is, the shop has it on paper. So does the statement.
- What is wrong there is put right with an entry in the week that is open now, with the first one in `corrects`. It is below zero
  when the shop paid too much.
- An entry of the open week can be changed in place. One that should not be there is changed to 0.

## Running it

    python3 -m ledger_service.standin_shares --store standin_shares.db book --day 2026-01-31
    python3 -m ledger_service.standin_shares --store standin_shares.db statement --day 2026-02-02

A shop is named by the order, not by the hall that picked it. A statement is one sum for a shop and a week, and it is made
once: a second `statement` of the same Monday changes nothing. A week in which a shop has no entry gives no statement. The
finance desk answers a shop from `entries`, so what is put right has to be readable there.
