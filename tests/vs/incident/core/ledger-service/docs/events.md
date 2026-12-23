# Events the ledger publishes

| Type | Shape | When |
|---|---|---|
| entry.booked | single | one merchant line |
| entry.booked | split | a marketplace order with a fee line |
| entry.booked | batch | month end adjustments |
| entry.reversed | single | a refund was booked |

Readers must get the job id, the entry id and the amount from every event.
