# Substitutions at picking

When a picker cannot fill a line of an order he takes something in its place, or leaves it out. What he may do depends on
what the customer said.

## What the customer says

At the checkout he chooses one of three, a row in `choices` for the order:

| `rule` | Means |
|---|---|
| `any` | replace it, and when what he gets costs more he pays the difference |
| `capped` | replace it, but he never pays more than for what he ordered |
| `none` | do not replace it, he gets the money for what is missing back |

An order without a choice is `capped`. The choice is about the whole order.

The checkout form sends its default (`any`) again when the page is loaded a second time, so an order can have more than one
row. A customer can never make his choice looser after he has sent it, so what comes in later and allows more counts for
nothing.

## What the picker's device sends

A picker takes the lines of a tote one after the other, and the device sends them when the tote is closed, which can be an
hour later. `picks` has a row for each line that was short:

| Field | Is |
|---|---|
| `msg` | the id of the message |
| `packs`, `short` | how many packs the line was for, and how many of them were not there |
| `cents_each` | what one ordered pack cost him at the checkout |
| `sub_article`, `sub_packs`, `sub_cents_each` | what went in instead, how many packs of it, and their price. 0 packs when nothing did |
| `rule` | the choice the answer to the device was based on |
| `picked_at` | when the picker took the line, `at` of the message |

The service answers the message. With `none` the picker leaves the line out. With the other two the substitute goes in: what
it costs is settled by the price run (`docs/subst_prices.md` in the settlement worker).

The settlement worker and the ledger take the picks over as they come in. The prices are written on the pick and stay with
it, whatever the price list says later.

## Halls and hours

There are two halls, `utr` and `alm`. `two_for_one` says whether a picker may give two small packs for a big one,
`choice_changes` whether a customer can still tighten his choice after the checkout, `night_shift` which halls pick through
the night, and `suggest_similar` whether the device proposes a substitute. All are in `config/subst_picks.json`, unless the
host has a setting of its own (`deploys show subst-picks prod`).

## Putting a pick right

- `rule` is changed in place. It has to say what the customer's choice was when the line was taken. The other fields are what
  went into the tote and stay.
- What a customer pays for a substitute that went in against his choice is put right with the money, not here (see
  `docs/subst_prices.md` in the settlement worker).
- A command that runs in production has the store and the repo and no log lines.
