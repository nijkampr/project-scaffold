# Thank-you messages

The morning after a payout was sent (the run is at 02:50), each customer behind it gets a message that names the charity his
round-up went to and the amount. The rows in `messages` are what was sent, taken from the lines of the payouts. An order gets
one message of the kind `thanks`. A month that is not over has no payout yet, so no message.

## Looking into a message

A customer who calls about a message is looked up by the order number, in `messages`. The job runs on `th-1` and writes one
`told` line for each message it sends, with the charity and the amount as they went out. The command is
`python3 -m settlement_worker.give_thanks --store FILE run --day DAY --payouts PAYOUTS`, with the store of the payouts to read
from. The amount in a message is the gift as the line of the payout had it.

## Putting a message right

A message cannot be taken back, so its row stays as it is. A customer who was told the wrong charity or the wrong amount gets
one more row of the kind `correction`, with what is right. The run does not make those.

## The table

`messages` has `id`, `order_no`, `kind` (`thanks` or `correction`), `charity` and `cents` as the customer was told them, and
`day`, the day the message went.
