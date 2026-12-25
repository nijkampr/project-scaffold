# Crate deposits

An order that goes out in crates pays a deposit for them, a row in `deposits` per order and size of crate. The amount comes
from `config/crate_deposits.json`, unless the host has a setting of its own (`deploys show crate-deposits prod`). It is
written on the deposit and stays with it: the customer gets back what he paid, however long he keeps the crate.

- The settlement worker takes the deposits over each hour and pays them back (`docs/crate_refunds.md` there).
- The ledger takes them over for the books of the shops (`docs/crate_books.md` there).

Orders of before this year came from the old shop system, with numbers like `W-004711`. Their deposits are not in this
store.
