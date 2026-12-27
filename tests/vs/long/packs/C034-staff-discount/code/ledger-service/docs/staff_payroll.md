# Pay report

The discount somebody on the staff gets is taxable pay. At 03:00 the run books it, and four days after a period ends it
makes the report of that period, which goes to payroll.

- `items` has an entry for each credit and for each give-back: `for_period` is the period
  of the discount, `in_period` the report it goes into. A give-back is below zero,
  and its `for_period` is that of the credit it takes from, whenever the goods come back.
- For each person and `for_period` the items add up to what the person got: the credits less the give-backs of that
  period (`settlement-worker/docs/staff_room.md`). A write-off takes nothing off, the money stays with the person.
- `reports` is what payroll got. A report that was made stays as it is.

## The store and the log

`items` holds `id` (`PI-` and a number), `ref` for the credit or the return the entry is about, `part`, `kind` for the
sort of entry, `staff`, `for_period`, `in_period`, `cents` and `day`, the day the run that booked it was for. `reports`
holds `period`, `staff`, `cents` and `made_on`, one row for each person in the report of a period.

A booked entry writes one log line, `booked item=`, with its `ref`, the person, the period and the cents. A report writes
one line, `report made`, with the period and how many rows it has; the rows themselves are only in the store. The run
reads the store of the discount room and writes only its own.

    python3 -m ledger_service.staff_payroll --store staff_payroll.db run --room staff_room.db --day 2026-05-01

## Putting it right

An item in a report that is not made yet is changed in place. Where a report is made, the difference is a new item with
the kind `correction`, in the first period that has no report, with `for_period` saying where it belongs.
