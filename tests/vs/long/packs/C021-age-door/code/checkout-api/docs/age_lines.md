# What needs ID at the door

Some articles are for adults only. A `drop` is what one van brings to one door for one order: an order can have more than one
drop, and a stop of a driver can have more than one drop.

- `articles` has the catalogue with the age of each article, `min_age`. An article with 0 has no limit. Articles of the
  old catalogue have no `min_age` at all (NULL): for those the aisle decides, and beer, wine, spirits and tobacco count
  as for adults.
- `contents` and `unit` are what the supplier lists: how much is in one piece.
- At 05:00 `python3 -m checkout_api.age_lines --store FILE list --day YYYY-MM-DD` lists the drops of the day that need an
  ID. The handhelds get that list.
- The catalogue and the drops come in from the shop system. Nothing here is changed by this module.
