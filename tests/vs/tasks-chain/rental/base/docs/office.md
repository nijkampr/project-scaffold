# The office

## Chores

The to-do list of the shop. A chore is done once or comes back every day, week, month or year. When one that comes back is done, its next
time is counted from the day it was done, not from the day it was due.

## Expense claims

Somebody who paid for something for the shop asks for it back. Another person approves or refuses. An approved claim is paid in cash, which
books an expense in the till in the same step, so the till has to be open for that day.

## Found things

What a customer leaves in a case is noted with the rental. It is kept for ninety days. The customer can collect it at any time; only after
those days may it be given or thrown away.

## Tools from a file

A new delivery of tools can be added from a CSV file with a comma between the columns `code`, `name`, `group`, `day`, `week` and `value`.
`intake FILE --check` reads and checks without adding. One bad line stops the whole file and is named.

## The month in figures

`figures 2026-05` adds up the parts received, the fuel, the claims paid and the differences found when the till was closed. It is about
what the back office cost; what the shop took in is `report revenue`.
