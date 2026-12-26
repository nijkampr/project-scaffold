# Missing packs

A customer who finds that a pack is not in his bag tells the driver, who has a button for it next to the one for a refusal.
It works the way a refusal does: each press is one message with `msg`, `device`, `tap`, `order_no`, `line`, `packs` and
`at`, and `missing` has a row for it. Two packs that turn up missing one after the other are two presses.

`device` and `tap` are as on the refusals (`docs/subst_door.md`): the numbers of a device start at 1 every morning, and only
the log line has them.

The money for a missing pack is settled by support, once a week, from this store. Nothing else reads it.

## Putting a row right

A row that should not count gets the `state` `repeat`, in place.

## Where it comes from

A customer who unpacks and finds a pack short presses on the driver's device while the driver is still there, or calls the
next day and somebody at support presses for him. A report says which line and how many packs. It does not say why the pack
is not there: the picker may have left it on the cart, or it went into the bag of the neighbour. Support reads the reports in
the morning and decides what each customer gets. Nothing is booked from them by itself.
