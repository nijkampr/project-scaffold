# Cold vans

The cold space of a van has a logger of its own. `cold-vans` flags a van for the fitter when its space was above the limit
for more than 30 minutes in a day, doors open and all.

- A logger sends a reading a minute while the van is out.
- At 02:50 the judge looks at the day before. The limit is in `config/cold_vans.json`.
- A flag is only a note for the fitter. Nothing is paid or claimed from it.
