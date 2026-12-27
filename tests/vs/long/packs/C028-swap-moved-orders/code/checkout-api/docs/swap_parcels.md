# Parcels and lists

An order goes out as one or more parcels. `parcels` has the address and the hall of each.

- A hall makes its list the evening before the day of delivery, at the time `list_at` in `config/swap_parcels.json` has for
  it. A parcel on a list (`listed`) is packed and driven as the list says. Nothing changes it after that.
- A parcel that is on no list yet (`due`) has the address and the hall of its order. Each list run first brings the parcels
  up to date with the orders, which `swap_moves` keeps.

## Putting a parcel right

A `listed` parcel stays: it is what happened. A `due` one gets the address and the hall its order should have, by hand
(`follow`) or with the next list run.
