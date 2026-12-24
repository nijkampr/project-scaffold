KIND = "build"
TITLE = "Monthly volume per shop for sales"
DEPENDS = ("T037",)
TEXT = """
Sales wants to see what each shop did in a month. The order store does not know the shop of an order, so the figures
are fed in: the paid orders of the month, one `shop:amount_minor` each, as they come out of the accounting export.

New module `checkout_api/shop_cli.py`:

- `volume(rows)`: `rows` are `(shop, amount_minor)` pairs; returns a list of `(shop, total_minor)` pairs, one per
  shop, sorted by shop id.
- `python3 -m checkout_api.shop_cli volume YYYY-MM shop:amount_minor ...` prints a line `shop total_minor` for each
  pair of `volume`, in that order. The month says which figures were fed in; a month without orders has no arguments
  after it.

`main(argv=None, conn=None, out=sys.stdout)` returns the exit status, like the other command line modules.
"""
CHANGELOG = {"checkout-api": "shop cli: `volume` shows what each shop did in a month"}
