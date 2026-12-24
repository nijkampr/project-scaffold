# Events the worker reads

| Type | Sent by | What happens |
|---|---|---|
| payment.authorized | checkout-api | a settlement job is opened |
| entry.booked | ledger-service | the job is marked settled |
| entry.reversed | ledger-service | the job is marked reversed |
| partner.notice | partner gateway | recorded only. The id is the one of the booking it is about |

## Parsing

`events.strict_parsing` decides what happens to an event that lacks a required key. With it off, the worker fills what it can from the job record and carries on. With it on, the event goes to the dead letter table.
