# Events the ledger publishes

| Type | When |
|---|---|
| entry.booked | one merchant line, or a marketplace order with a fee line, or a month end adjustment |
| entry.reversed | a refund was booked |

Readers must get the job id, the entry id, the amount and the reference of the money movement from every booking.
The names on the wire are kept apart from the names in the store.
