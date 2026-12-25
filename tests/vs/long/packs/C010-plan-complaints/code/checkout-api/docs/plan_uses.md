# Deliveries on a plan

A member gets six free deliveries in every thirty days of the plan, counted from the day the plan began. After those, a
delivery costs the delivery fee, as it does while the plan is paused.

- The delivery planner sends a message for each drop: a van stopping at a door with goods of an order. `uses` has a row for
  each drop of a member.

| Field | Is |
|---|---|
| `drop_id` | the id of the drop |
| `order_no` | the order the goods belong to |
| `member` | whose plan |
| `day` | the day of the delivery |
| `kind` | `free`: it uses one of the six. `fee`: the member pays. `same`: it costs nothing and uses nothing |
| `cents` | the fee, 0 for the others |
| `state` | `open` or `collected` for a fee, `none` where there is nothing to pay, `dropped` for a fee we gave up |

- The fee and the number of free deliveries are in `config/plan_uses.json`, unless the host has a setting of its own
  (`deploys show plan-uses prod`).
- On Monday and Thursday at 06:00 the open fees of the days before go to the bank.
- Somebody without a plan, or with a plan that has ended, gets no row: the checkout charged the delivery with the order.
- `credits` has money given back for a fee that was collected.

## Putting a delivery right

An `open` fee that is not owed becomes `dropped`. A fee that was `collected` stays as it is, and `credits` gets a row for it,
with the amount that is not owed. Where a row is there, the money has been given back already. Rows of `uses` are not
removed. We do not charge after the fact for a delivery we let through for free.
