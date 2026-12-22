"""Commands for products and customers."""
from ..catalog import prices, products
from ..customers import customers, loyalty
from ..money import parse_amount


def product_add(conn, cfg, args):
    products.add(conn, args.sku, args.name, parse_amount(args.price), args.category,
                 args.reorder_level)
    return args.sku


def product_price(conn, cfg, args):
    prices.change(conn, args.sku, parse_amount(args.price))


def customer_add(conn, cfg, args):
    limit = None if args.limit is None else parse_amount(args.limit)
    return str(customers.add(conn, args.name, limit))


def customer_points(conn, cfg, args):
    return str(loyalty.points(conn, args.customer))
