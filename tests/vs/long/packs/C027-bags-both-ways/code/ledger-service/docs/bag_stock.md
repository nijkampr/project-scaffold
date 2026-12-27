# Bags on the shelves

A bench takes a stack of bags off the shelf and scans the stack. `moves` has a row per stack.

- A shelf scanner holds a message until it is answered, and sends it again under the same `msg`. Its `scan` is a counter of
  its own that starts at 1 again after every change of battery, so two stacks of a day can have the same number. `msg` is
  what tells stacks apart.
- At 23:50 the run counts each day before that has no count yet, per hall and kind.

`python3 -m ledger_service.bag_stock --store FILE take --file messages.json` takes a file of messages.

The counts are what the buyer orders from. A count is not changed.
