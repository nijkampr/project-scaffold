# Price messages to the shelves

Each shop has price tags that a gateway writes over the radio. A shelf has to show for goods the price that holds at that
moment, so that what a customer reads there is what the checkout takes.

- `changes` is the price list, taken over as the buyers enter it (`docs/label_prices.md`).
- At 00:05 the night send puts out a message for each change that has started and that a shop does not have yet, and for
  each shelf in `queue`. `sends` has every message.
- The gateway answers each message with `shown` or `failed`. A failed one is sent once more right away.
- A tag shows what it was told last. Of the messages it has shown, that is the one it took over last: at `state_at`, or at
  `show_from` when that is later.
- `labels` has what each tag shows now.

## Putting a shelf right

- What a tag showed in the past is what it showed. A message is never changed or taken out, with one exception: a message
  that did not show is `failed`, whatever had been written for it before. `labels` then says what the tag shows.
- A tag that shows something else than the price that holds gets a new message: put it in `queue`, and the next night send
  writes the price that holds by then.

## What a message has

The shop, the goods (`sku`), the change it is for, and the price as the tag is to show it: `cents` for one, and for a
multi-buy `multi` and `multi_cents`. `sent_at` is when it went out and `attempt` counts the sends of that change to that
shop. `state` is `sent` until the gateway has had its say, and `state_at` is when it did. A tag has room for one price of
goods, so a message replaces what was on it.
