# Claims on carriers and suppliers

Some of what customers hand to drivers is not our loss.

| Handed over as | Who pays |
|---|---|
| `damaged` | the carrier of the round: he answers for what is broken when it arrives, so for what a customer shows him at the door |
| `faulty` | the supplier of the thing, whenever it shows |
| `wrong`, `unwanted` | nobody: that is our own |

- `costs` has the supplier of each thing and what one single piece costs us. A claim is for that, times the number.
- `handbacks` is the copy of the hand-backs. `visit_no` is the order of the delivery the driver was making, and
  `delivered` the day the order of the goods was delivered.
- At 02:45 the run makes the claims. On Monday at 06:30 the open ones are sent: `open`, then `sent` with `sent_on`.

## Putting a claim right

- A claim that should not be gets the state `dropped` while it is open. A hand-back that is none has no claim.
- A sent claim is never changed. We give it back with a row in `credits`. A claim has one credit at most, whoever gave it.

## When a carrier or a supplier answers

A claim is a request, not yet money. A carrier has four weeks to say that he does not agree, and most of what he sends back
is about a day on which his own list says something else. A supplier asks for the batch on the label when it is about
mould or a leaking seam. Finance handles both by hand and writes a credit where we give in. We keep the claim as it was
made, so that the figures of a quarter can be added up again later.
