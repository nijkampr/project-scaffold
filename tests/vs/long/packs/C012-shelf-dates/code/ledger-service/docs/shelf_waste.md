# What is thrown out

- At the end of the day the waste scanner of a hall sends, for each lot it binned from, how many packs of that lot
  went out that day in all. It sends the figure again when somebody finds another pack.
- At 23:40 the count keeps one figure for each lot and day in `waste`: the last one that was sent. They are not added
  up, because each report is the total so far.
