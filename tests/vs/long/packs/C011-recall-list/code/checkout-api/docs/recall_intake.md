# Recall intake

A supplier who calls goods back sends us a message. It lands in `inbox`: who sent it, his own number for the recall,
the article, the lots, and a count of how often he changed it (`revision`, 1 for the first).

- At 00:10 the run empties the inbox. A recall is a supplier with his number: two suppliers may use the same number.
- `recalls` has one row for each, `lots` one for each lot it names. The holds read the lots the same night.
- A lot number is the supplier's own and says nothing on its own: two articles can have a lot of the same name.

## Putting a lot right

A lot that should be there and is not is added to `lots` for its recall. Nothing is taken out of the table: a supplier
who was too careful says so to the desk, and the shops are told by hand. The holds, the warnings and the money follow
by themselves in the night after.

## When a supplier phones

The desk asks him to send it. What is only said on the phone is in no table, and the night knows nothing of it.
