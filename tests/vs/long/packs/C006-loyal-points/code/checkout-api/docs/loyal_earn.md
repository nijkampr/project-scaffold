# Points for what is delivered

A customer with an account gets points for what reaches his door. A guest gets none: there is nothing to put them on.

- The delivery message has the order, the account, the shop that sold it, the amount (`cents`) and the part of the amount that
  gives points (`pointed_cents`). Deposits, stamps and tobacco give no points, so the two can differ.
- A delivery gives a point for each whole euro of `pointed_cents`, rounded down.

`deliveries` has a row for each delivery that was taken, `grants` a row for the points it gave. The message of a grant goes on to
the returns, the expiry, the books and the letters by the feed: they keep copies and never write here.

## Putting points right

- A grant is never changed or taken out. Points that are missing are a new grant, with the day of the delivery they were for.
- Support adds a grant of its own, with its name in `who` and no `delivery`. An order that support made up for is settled.
- The books of the shops take what the feed sends them. Points that are put right later, by hand or by a command, are not fed to
  them: head office carries those.
- A repair that needs what only the log lines say keeps it in a file in this repo and reads it from there. A command in
  production has the store and no log lines.
