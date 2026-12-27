# Litres for the figures

At 23:30 `python3 -m ledger_service.fuel_litres --store STORE count --day D` adds up the fills before D for each van and
month in `totals`. The figures of the year are about vans and what they use, so they are kept by plate and by nothing else:
a van that goes to another carrier in the middle of a month keeps one total.

## What it is for

Once a year the company reports what its rounds used. The totals are a figure about vans, not about money, and no payment
follows from them. `fills` has each fill as it came over, `totals` the millilitres of each plate and month, written again in
full by every run, so a fill that comes in late is counted by the next night.
