"""Commands for products and customers."""
from .. import search
from ..catalog import categories, importing, listing, prices, products
from ..customers import customers, loyalty
from ..money import parse_amount, parse_percent


def product_add(conn, cfg, args):
    products.add(conn, args.sku, args.name, parse_amount(args.price), args.category,
                 args.reorder_level)
    return args.sku


def product_price(conn, cfg, args):
    prices.change(conn, args.sku, parse_amount(args.price), args.date)


def customer_add(conn, cfg, args):
    limit = None if args.limit is None else parse_amount(args.limit)
    return str(customers.add(conn, args.name, limit))


def customer_points(conn, cfg, args):
    return str(loyalty.points(conn, args.customer))


def product_list(conn, cfg, args):
    return listing.render_products(conn, args.retired)


def product_show(conn, cfg, args):
    return listing.render_product(conn, args.sku)


def product_history(conn, cfg, args):
    return listing.render_history(conn, args.sku)


def price_list(conn, cfg, args):
    return listing.render_price_list(conn, args.date)


def product_rename(conn, cfg, args):
    products.rename(conn, args.sku, args.name)
    return "renamed %s" % args.sku


def product_category(conn, cfg, args):
    products.set_category(conn, args.sku, args.name)
    return "%s is in %s" % (args.sku, args.name)


def product_supplier(conn, cfg, args):
    products.set_supplier(conn, args.sku, args.supplier)
    return "%s is bought from supplier %d" % (args.sku, args.supplier)


def product_retire(conn, cfg, args):
    products.retire(conn, args.sku)
    return "retired %s" % args.sku


def product_restore(conn, cfg, args):
    products.restore(conn, args.sku)
    return "restored %s" % args.sku


def category_list(conn, cfg, args):
    return listing.render_categories(conn)


def category_rename(conn, cfg, args):
    categories.rename(conn, args.old, args.new)
    return "renamed %s to %s" % (args.old, args.new)


def category_raise(conn, cfg, args):
    raised = prices.raise_category(conn, args.name, parse_percent(args.percent), args.date)
    return "raised %d prices" % len(raised)


def product_import(conn, cfg, args):
    counts = importing.load(conn, args.path, args.date)
    return "added %d, repriced %d" % (counts["added"], counts["repriced"])


def find(conn, cfg, args):
    return search.render(search.rows(conn, args.text))
