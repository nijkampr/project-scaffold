# Leaflets

Each order with a round-up gets a leaflet in the bag about the charity people are giving to when the bag arrives. At 22:00 the
run makes those of the next day. The leaflet is news about the month in which it is read, so it goes by the calendar of the day
of delivery, also when the customer ticked the box for another charity. It says nothing about where his own gift goes.

## Looking into a bag

The run on `gl-1` writes a `leaflet` line for each bag and one `leaflets made` line at the end, with the day and the number
of orders. A shop that says a bag had no leaflet is asked for the order number; an order cancelled before the run gets none.
A leaflet is paper in a bag and is not corrected afterwards. The command is
`python3 -m ledger_service.give_leaflets --store FILE make --day DAY --gifts CHECKOUT`, with the day of delivery as `DAY`.

## The table

`leaflets` has `order_no`, `day` (the day of delivery the leaflet was made for) and `charity`. A row is made once; a bag that
did not go out keeps its row.
