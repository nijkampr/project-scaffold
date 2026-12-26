# Weighing at the picking

The picker puts the goods on the scale of his bench and presses once. The device sends a reading: the line, the hall, the
number of the scale, the grams and the time.

- `lines` is the pick list: each line with the weight that was asked for.
- `readings` has what the goods weighed, a row for each reading. A line that does not go in one bag is weighed bag by
  bag, and its readings add up.
- The settlement worker takes the readings over each hour and so does the stock count of the ledger. What a scale reads
  too much or too little is found at the morning check and taken off by the settlement, not here.

## Putting a reading right

A reading that does not say what the goods weighed is put right where it is: `grams` is changed, nothing else, and no
row is added. The log line of the reading keeps what the device sent, so a repair goes by that and can tell whether it
was done before. The copy of the settlement worker and the stock do not follow by themselves, each has its own page.
