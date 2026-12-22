"""Commands that move money: payments and returns."""
from ..money import format_amount, parse_amount
from ..orders import create
from ..payments import allocation, payments
from ..returns import returns


def pay(conn, cfg, args):
    payments.pay(conn, args.order, parse_amount(args.amount), args.date, args.reference)
    currency = create.get(conn, args.order)["currency"]
    return "open %s" % format_amount(allocation.open_amount(conn, args.order), currency)


def take_back(conn, cfg, args):
    return str(returns.return_goods(conn, args.order, args.line, args.qty, args.date,
                                    reason=args.reason, restock=not args.no_restock, cfg=cfg))
