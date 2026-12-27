# The accounts of the carriers

Each carrier has one account for goods that arrived in bad shape. An entry above nothing is what the carrier owes us.

| `kind` | Is | `ref` |
|---|---|---|
| `claim` | a claim on the carrier | the claim |

- At 03:10 the job books every claim that has no entry yet. A claim of nothing gets none.
- A claim is booked once. The account has for each claim what the claim says: when a booked claim changes later, the
  difference goes on the account as a correction.
- On Monday at 07:00 each carrier gets a statement of the week before. What is on a statement is closed.

## Putting an entry right

An entry is never changed or removed. What is wrong on an account is put right with an entry of `kind` `correction`, dated
the day it is made, with the same `ref` and `corrects` naming the entry it is about. Its `cents` is the difference.

## Statements and balances

A statement is the sum of the entries dated in the week before, whatever week the goods were delivered in. A correction
that is made this week is therefore on next Monday's statement, and the statement it corrects stays as it was sent.

`python3 -m ledger_service.damage_books --store FILE balance` prints what each carrier owes in all. The log has
`entry booked` for each entry, with its kind, the claim or note it is about and the cents, and `statement sent` for each
statement. A warning that the store is busy is the job waiting for another reader, and it asks again.
