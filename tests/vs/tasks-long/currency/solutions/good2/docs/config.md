# Configuration

An INI file, given with `--config`. A line that starts with `;` or `#` is a
comment. Every key may be left out; its default then applies.

## Validation

Every key is listed on this page and validated when the program starts; a value that cannot be used stops it with a `ConfigError` naming the key.

A section or key that is not on this page is refused in the same way. The
command line prints the message and exits with code 2.

## Keys

| Key | Type | Default | Must be |
|---|---|---|---|
| `shop.name` | text | `tallyshop` | not empty, at most 80 characters |
| `shop.address` | text | empty | at most 200 characters |
| `tax.vat_rate` | percentage | `21` | 0 to 100, at most 2 decimals |
| `payment.days` | whole number | `30` | 0 to 365 |
| `shipping.fee` | amount in EUR | `0` | not negative, at most 2 decimals |
| `shipping.free_above` | amount in EUR | empty | empty (never free) or an amount |
| `returns.window_days` | whole number | `0` | 0 to 365; `0` is no limit |
| `documents.reminder_days` | whole number | `7` | 1 to 90 |
| `documents.footer` | text | empty | at most 200 characters |
| `stock.reorder_level` | whole number | `0` | 0 to 1000000 |
| `stock.order_up_to` | whole number | `0` | 0 to 1000000 |
| `sales.currencies` | currency codes, comma separated | empty | codes of three capital letters, each with a rate under `[fx]` |

What the offered currencies are for is described with
[currencies](currencies.md).

## Exchange rates

The section `[fx]` has one key per currency.

| Key | Type | Default | Must be |
|---|---|---|---|
| `fx.CODE` | rate: units of CODE for one EUR | none | above zero, at most 6 decimals |

`CODE` is three capital letters and not `EUR`, for example:

```
[fx]
USD = 1.10
GBP = 0.85
```

A rate is used when a [supplier invoice](purchasing.md) in that currency is
entered, and is stored with the invoice. It is also used when an
[order](currencies.md) is put into that currency, and is stored with the order.

## Changing the file

The file is read at the start of each command. A new VAT rate, fee or number of
payment days applies to what is made from then on; lines and due dates that
exist keep theirs.

`examples/shop.ini` is a working example.
