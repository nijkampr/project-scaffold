# Visits

Each driver has a device. When he rings at a door it sends one message, and the devices' messages come in as batches
(`take --file`, a message a line):

| Field | Is |
|---|---|
| `msg` | the id of the message |
| `van` | the van the device belongs to |
| `stop` | the label he scanned on the box |
| `result` | `delivered`, or `nobody` when no one opened |
| `at` | when he rang (UTC) |

- `visits` keeps each message with the stop and the round it was done on, `stops` has the last word about the stop.
- At 22:00 the day is gone through: where nobody opened, `follow_ups` says what comes next, `again` with the day a van
  goes out again. The planner takes a stop for each of those off the follow-ups by itself, every hour.
- `settled` has the orders support closed by hand, with the money back to the customer. Nothing more is planned for them.

The van is not kept. The log line of the message has it, and log lines are thrown away after two weeks. A command that runs
in production has the store and the repo and no log lines: what it needs from those goes into a file in the repo.

## Who gets what

Each hour the settlement worker takes over the visits (`docs/route_pay.md` there) and the follow-ups that send an order
back to the hall (`docs/route_returns.md` there).

## Putting a visit or a follow-up right

- The round of a visit is changed in place.
- A follow-up is changed in place as well. One that should not have sent an order back becomes `again`, with the next day a
  van can go: the day of the repair or a later one. An order in `settled` stays as it is.
- Nothing is taken out of `visits`.
