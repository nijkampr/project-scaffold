# What a driver is handed at the door

A customer can give things to the driver: they are damaged, wrong or not wanted. The driver presses it on his handheld,
and the handheld sends a message. The gateway hands the messages to `take` in a file, every few minutes.

| Field | Is |
|---|---|
| `msg` | the number of the message |
| `handheld`, `press` | the handheld, and the count of the press on it: each handheld counts its presses up for as long as it lives |
| `order` | the order the goods came with |
| `visit` | the order of the delivery the driver was making: the same one, for what is handed over as the goods arrive |
| `sku`, `qty` | what, and how many the driver holds in his hand |
| `reason` | `damaged`, `faulty` (bad inside, like a leaking seam or mould), `wrong` or `unwanted` |
| `carrier`, `day` | whose round it was, and its day |
| `at` | when we received it |

- `handbacks` has a row for each thing that was handed over. A hand-back that arrives twice is taken once.
- `state` is `taken`. See below for the other one.

## Putting a hand-back right

- A second sending of the same press that was taken as a hand-back gets the state `double`. The one received first stays
  `taken`. No row is removed or changed otherwise.
- What was made from a double elsewhere is put right there, as each of those pages says.
- The count of the press is not in the store: the log lines have it, and we throw them away after two weeks. A command in
  production has the store and the repo and no log lines.

## What the handheld shows

The driver picks the order, then the thing, then types how many he holds and why. The screen says what was taken as soon as
we answer, and nothing more: what a customer gets back is not worked out on the handheld, and a driver does not promise an
amount at the door. A customer who asks is told that it shows on his account once the money has left us. A thing that was
chosen by mistake is not undone on the handheld, the driver rings the planner, who writes it on the list of the day.

## What the others get

The settlement worker and the ledger each keep a copy of the hand-backs, with their ids.

## The handhelds

What they are set to is in `config/takeback_door.json`, unless the host has a setting of its own (`deploys show
takeback-door prod`):

| Setting | Says |
|---|---|
| `resend_after_s` | after how many seconds without an answer a handheld sends again, 0 for never |
| `keep_without_signal` | a handheld that has no signal keeps a message, and sends it when it has one, which may be days later |
| `take_later` | a driver may take what belongs to an earlier delivery than the one he is making |
