# Cold boxes

`cold-boxes` knows where each box is. The hall scans a box out with the order in it, and scans it back when the driver
brings it in.

- A scanner of the hall is on the network of the hall and has no store of its own: a scan arrives the moment it is made, or
  it fails and the person scans again. So a box that is scanned back is back from the order it last left with.
- At 23:00 the job notes the boxes that left that day and are not back. The desk calls the driver about them.
