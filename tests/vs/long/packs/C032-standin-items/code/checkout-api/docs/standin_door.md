# Stand-ins handed back

A stand-in has a sticker with the number of its pick. A customer who does not take it gives it back to the driver, who scans
the sticker, says how many packs came back and picks a reason in the driver app. Each scan is one message and a row in
`refusals`. A customer may give back some packs and keep the others, not a part of a pack or of a piece that was weighed.

The settlement worker takes the rows over and decides what money goes back (`docs/standin_credits.md` there). This module
keeps what the app sent, whatever the reason says.

## What a scan looks like

`msg` is the number of the scan, `pick` the number on the sticker, `order_no` the order, `packs` how many packs came back,
`reason` what the driver picked and `at` when he scanned. The app holds a scan while a driver has no signal, so a scan can
come in hours after the delivery, and the same scan can come twice. A second one with the same `msg` changes nothing.

    python3 -m checkout_api.standin_door --store standin_door.db take --file scans.jsonl

`standin-door` logs each scan it takes. What a customer says on the phone is not here: support books what it gives from the
till in the settlement worker.
