# Statements

On Monday at 05:00 `python3 -m settlement_worker.fuel_statements --store STORE build --day D` makes a statement for each
carrier with rounds in the week before. The build runs every night and does nothing on other days. At 09:00 `send.send`
passes the open statements to the bank.

- `lines` has the surcharge lines as they came over from the surcharge. A line that is on a statement has its id in
  `statement`.
- `caps` has the weekly cap of a carrier that has one in its contract. The cap is on what is sent to the carrier for a
  week: whatever else is taken off or added for that week comes before the cap, not after it.

## Putting a statement right

A statement that is made stays as it is, sent or not, and so do the lines that are on it. Lines that are on no statement
yet are changed like the line they came from (`fuel-surcharge`): they will be on the next one.

## What a statement holds

| column | what it is |
| --- | --- |
| `id` | `FS-`, the carrier and the Monday of the week it is about |
| `rounds_cents` | what the lines of that week add up to |
| `cards_cents` | what was filled on the cards of the company that week |
| `cents` | what is sent |
| `made_on` | the Monday it was made |
| `state` | `open` until it goes to the bank, then `sent` |

A week is Monday to Sunday. A line or a fill is of the week of its own day, whenever it came in. A statement is made once for
a carrier and a week: the number holds both.

## What the log says

`line taken over` is a line arriving from the surcharge. `statement made` has the number, the carrier, the rounds and what is
sent. `statement sent` is the statement going to the bank.

## Adjustments by hand

The desk or finance can enter an adjustment themselves, for a carrier and a week, with their reason. It is paid with the next
statement like any other, and it counts towards what that week should have been.

## Questions the desk gets

*Why is less sent than the rounds add up to?* A cap, a fill on the cards, or both. The statement has the rounds, the cards
and what is sent next to each other, so the carrier can follow it.

*Why is a fill not on this statement?* It was filled after the week ended, so it is of the next week.

*Why was nothing added for a difference that was found?* It is added on the next Monday, as an adjustment for the week it is
about. Nothing is sent between two Mondays.
