# Stand-ins on pickup orders

A customer who collects his order at a shop pays the stand-ins at the counter. `lines` has the stand-ins of the order as the
hall sent them with the tote, and the till calls `settle` when he comes. A stand-in costs what it is worth, and never more than
he paid for the packs it stands in for. `payments` has what was taken, once an order. A payment is never changed: what was
too much is given back from the till.

## At the till

The till sends `settle` with the order and the day. A second call for the same order takes nothing and answers with what was
taken the first time, so a till that lost the answer asks again. The lines of an order are there from the moment its tote is
closed, and a customer can collect from that afternoon. `standin-counter` logs each order it takes money for.

    python3 -m checkout_api.standin_counter --store standin_counter.db settle --order SO100000 --day 2026-01-31

A pickup order has no driver, so nothing comes back at the door. What a customer does not want he leaves on the counter and
is not asked to pay for, which is up to the till and not to this module.
