# Stand-ins at picking

When an article of an order is not on the shelf, the picker takes another one in its place, a stand-in. The promise on the
site and in the app: a customer never pays more for a stand-in than he paid for what it stands in for.

## The customer's switch

In his account a customer can switch stand-ins off and on. `switches` has a row for each time he did: `account`, `allowed`
and `at`, the moment as it was sent with it. What counts is how the switch stands when the message of the handheld comes in.
An account that never touched it takes stand-ins. A turn counts until
the customer turns the switch again, however long ago that was.

## What the handheld sends

One message for each stand-in. `msg` is the number of the message, and `at` the moment the picker took the line.

| Field | Is |
|---|---|
| `order_no`, `line`, `account`, `shop`, `hall` | the line, and whose it is |
| `article`, `packs`, `cents_each` | what was ordered, how many packs, and the price of one at the checkout |
| `short` | how many of those packs this stand-in is for |
| `sub_article`, `sub_qty`, `sub_cents` | what went in: how many, and the price of one |

`picks` keeps a row for each, with `ok` (whether the switch allowed it). A line can have two stand-ins, each with its own
message and its own `short`.

## Putting a pick right

- `ok` is put right in place. The other fields are what the handheld sent and stay. Nothing is taken out.
- `ok` says what the customer's switch said for the line. A stand-in that went in against it is the customer's to keep: he pays
  nothing for it, and the shop pays no share.
- The rows of `switches` are as they were sent. One that was cleared out while it was the latest turn of its account goes back
  as it was: `account`, `allowed` and `at`.
- A command that runs in production has the store and the repo and no log lines. What it needs from those goes into a file
  in the repo.
- The settlement and the ledger keep a copy of a pick as it came in. A row changed by hand here is not sent to them again.
  Their copies are put right in the same way.

## Running it

The handhelds of both halls put their messages in a file, a JSON object a line, and `take` reads it. The customer app does the
same for the turns of the switch, with `switch`. Both keep what they are sent in `--store`:

    python3 -m checkout_api.standin_picks --store standin_picks.db take --file messages.jsonl
    python3 -m checkout_api.standin_picks --store standin_picks.db switch --file turns.jsonl

A message that is read a second time counts once, so a file that was cut off can be read again as a whole. A handheld that
lost the network keeps its messages and sends them when the tote is closed. `take` answers whether the stand-in may go in,
and the picker takes it out again when it may not.

## Reading the log

`standin-picks` writes a line for every message it took and for every turn of the switch, with the fields as they came. The
hosts are `sp-1` for the first hall and `sp-2` for Almere. A line `tote closed` is the handheld saying that a tote is done, with
how many lines it has and how many of them came short. Most totes have nothing short.
