# Tools on the shelf

## Inspections

`inspection add` notes who inspected a tool and whether it passed. A passed tool has a certificate that holds for a number of months,
twelve unless said otherwise. A failed inspection needs a note. `inspection due` lists the tools without a certificate that holds.

Inspections inform the counter. They do not stop a rental: whoever hands the tool out decides.

## Stocktake

Once a year every tool on the premises is scanned. `stocktake finish` lists what is missing (not scanned and not out with a customer)
and what is in the shop while the books say it is out. One stocktake runs at a time.

## Tool sheets

A sheet holds weight, power and noise, and warnings in plain words. It is printed with `sheet show TOOL --file F` and goes along with
the tool. A tool of 80 dB or louder gets the advice to wear ear protection.

## Accessories

Bits, blades and hoses go along with a tool of their group, at no cost. The shop counts how many it owns and how many are lent out.
`accessory missing` lists what did not come back with a returned tool; `accessory lost` writes it off.
