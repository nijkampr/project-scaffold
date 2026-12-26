# The books of the halls

A hall that sends a pack with a near date pays for what the customer gets back. Each hall has an account.

## Entries

| kind | what it is |
|---|---|
| `credit` | what a customer got back, taken off the account of the hall that packed the parcel |
| `written_off` | what we gave too much and do not ask back: the company bears it, the hall gets it back |
| `correction` | puts an earlier entry right, which it names in `corrects` |

`ref` is the credit and `order_no` its order.

- At 03:10 the run books what is new in the store of the credits (`--credits`): each credit once, and each write-off
  once.
- On Monday at 07:00 each hall gets its statement of the week before.
- The account of a hall says for every order what that order got: its credits that are not `withdrawn`, less what was
  written off (`docs/shelf_credits.md` in the settlement repo).

## Putting an entry right

- An entry of a week that has its statement stays as it is, for good. What it should have been is made up with a
  `correction` dated today.
- An entry of the week that is still open is changed in place or gets a `correction`, whichever is easier.
- A correction has the hall, the order and the credit of the entry it corrects.
- A repair does not take entries out.
