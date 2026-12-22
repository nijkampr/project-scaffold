"""Commands for reports."""
from ..payments import overdue
from ..reports import aging, daily, sales, top_customers, vat


def sales_report(conn, cfg, args):
    return sales.render(conn, args.start, args.end)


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
