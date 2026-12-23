"""Handing tools out, taking them back and taking money."""
from toolhire.rules import dates, money
from toolhire.store import rentals


def rental_out(args, conn, cfg):
    print(rentals.out(conn, args.customer, args.tool, dates.parse(args.date), args.days))


def rental_return(args, conn, cfg):
    fee = rentals.give_back(conn, cfg, args.rental, dates.parse(args.date))
    rental = rentals.get(conn, args.rental)
    print("price: %s" % money.show(rental["price_cents"]))
    print("late fee: %s" % money.show(fee))
    print("to pay: %s" % money.show(rentals.owed(conn, args.rental)))


def rental_show(args, conn, cfg):
    rental = rentals.get(conn, args.rental)
    print("rental %d: %s (%s) for %s" % (rental["id"], rental["code"], rental["tool_name"], rental["customer_name"]))
    print("out %s, due %s, back %s" % (rental["out_date"], rental["due_date"], rental["return_date"] or "-"))
    print("price %s, late fee %s" % (money.show(rental["price_cents"]), money.show(rental["late_cents"])))
    print("to pay: %s" % money.show(rentals.owed(conn, args.rental)))


def rental_open(args, conn, cfg):
    for row in rentals.open_rentals(conn):
        rental = rentals.get(conn, row["id"])
        print("%d  %s  %s  due %s" % (rental["id"], rental["code"], rental["customer_name"], rental["due_date"]))


def pay(args, conn, cfg):
    rentals.pay(conn, args.rental, money.parse(args.amount), dates.parse(args.date))
    print("to pay: %s" % money.show(rentals.owed(conn, args.rental)))


def register(sub):
    rental = sub.add_parser("rental", help="rentals").add_subparsers(dest="action", required=True)
    out = rental.add_parser("out")
    out.add_argument("customer", type=int)
    out.add_argument("tool")
    out.add_argument("--date", required=True)
    out.add_argument("--days", type=int, required=True)
    out.set_defaults(run=rental_out)
    back = rental.add_parser("return")
    back.add_argument("rental", type=int)
    back.add_argument("--date", required=True)
    back.set_defaults(run=rental_return)
    show = rental.add_parser("show")
    show.add_argument("rental", type=int)
    show.set_defaults(run=rental_show)
    rental.add_parser("open").set_defaults(run=rental_open)

    parser = sub.add_parser("pay", help="take a payment on a rental")
    parser.add_argument("rental", type=int)
    parser.add_argument("amount")
    parser.add_argument("--date", required=True)
    parser.set_defaults(run=pay)
