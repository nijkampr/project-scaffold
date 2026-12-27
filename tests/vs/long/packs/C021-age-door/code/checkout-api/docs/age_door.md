# The check at the door

Before goods for adults are handed over, the driver asks for ID and presses the answer on the handheld. The handheld sends
a message, and `intake.take` writes it in `checks`.

| Column | What |
|---|---|
| `drop_id` | the drop, see `docs/age_lines.md` |
| `result` | `ok` or `refused` |
| `at` | when the driver pressed (UTC), from the handheld |
| `by` | the number of the message, or `close`, or `desk` |

- When the answer is `refused`, the goods for adults stay in the van and the money for them goes back
  (`settlement-worker`, `age_refunds`).
- A handheld sends a message again when it does not hear that it arrived. It is the same message, with the same number
  and the same time.
- At 22:00 `python3 -m checkout_api.age_door --store FILE close --day YYYY-MM-DD` closes the day: a drop without a check
  was not handed over, and counts as `refused`.
- Every customer is asked himself. Two people behind one door are two customers, and each drop of another round is
  another visit of another driver.

## Putting a check right

The check is changed in its row: `result`, and the `at` and `by` of the message that says what happened at the door.
Nothing is removed. A row the desk has put right by hand (`by` is `desk`) stays as it is, whatever came in.
`age_refunds` and `age_fees` in `settlement-worker` read this store, so their records are put right after this one.
