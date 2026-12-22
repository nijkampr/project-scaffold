"""Commands for reports."""
from ..payments import overdue
from ..reports import (aging, daily, product_data, purchases, quantities, sales, stock_value,
                       top_customers, vat)


def sales_report(conn, cfg, args):
    return sales.render(conn, args.start, args.end, cfg.fx_ppm)


def vat_report(conn, cfg, args):
    return vat.render(conn, args.start, args.end)


def top(conn, cfg, args):
    return top_customers.render(top_customers.rows(conn, args.limit))


def overdue_report(conn, cfg, args):
    return overdue.render(overdue.rows(conn, args.date))


def daily_report(conn, cfg, args):
    return daily.render(daily.rows(conn))


def aging_report(conn, cfg, args):
    return aging.render(aging.rows(conn, args.date))


def stock_value_report(conn, cfg, args):
    return stock_value.render(stock_value.rows(conn))


def units_report(conn, cfg, args):
    return quantities.render_units(quantities.unit_rows(conn, args.start, args.end))


def movements_report(conn, cfg, args):
    return quantities.render_movements(quantities.movement_rows(conn, args.start, args.end))


def returns_report(conn, cfg, args):
    return quantities.render_returns(quantities.return_rows(conn, args.start, args.end))


def price_changes_report(conn, cfg, args):
    return product_data.render_price_changes(
        product_data.price_change_rows(conn, args.start, args.end))


def categories_report(conn, cfg, args):
    return product_data.render_categories(product_data.category_rows(conn))


def purchases_report(conn, cfg, args):
    return purchases.render(purchases.rows(conn, args.start, args.end))


def unsold_report(conn, cfg, args):
    return quantities.render_unsold(quantities.unsold_rows(conn, args.start, args.end))


def backorders_report(conn, cfg, args):
    return quantities.render_backorders(quantities.backorder_rows(conn))
