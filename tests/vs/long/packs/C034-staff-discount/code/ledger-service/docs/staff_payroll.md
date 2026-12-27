# Pay report

The discount somebody on the staff gets is taxable pay. At 03:00 the run books it, and four days after a period ends it
makes the report of that period, which goes to payroll.

- `items` has an entry for each credit and for each give-back: `for_period` is the period
  of the discount, `in_period` the report it goes into. A give-back is below zero.
- For each person and `for_period` the items add up to what the person got: the credits less the give-backs of that
  period (`settlement-worker/docs/staff_room.md`). A write-off takes nothing off, the money stays with the person.
- `reports` is what payroll got. A report that was made stays as it is.

## Putting it right

An item in a report that is not made yet is changed in place. Where a report is made, the difference is a new item with
the kind `correction`, in the first period that has no report, with `for_period` saying where it belongs.
