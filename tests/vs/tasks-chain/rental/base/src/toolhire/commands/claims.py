"""Expense claims of the staff."""
from toolhire.rules import dates, layout, money
from toolhire.store import claims


def claim_ask(args, conn, cfg):
    print(claims.ask(conn, args.who, money.parse(args.amount), args.what, dates.parse(args.date)))


def claim_approve(args, conn, cfg):
    claims.approve(conn, args.claim, args.by)
    print("approved %d" % args.claim)


def claim_refuse(args, conn, cfg):
    claims.refuse(conn, args.claim)
    print("refused %d" % args.claim)


def claim_pay(args, conn, cfg):
    claims.pay_out(conn, args.claim, dates.parse(args.date))
    print("paid %d" % args.claim)


def claim_list(args, conn, cfg):
    found = claims.listing(conn, args.state)
    rows = [(row["id"], row["date"], row["name"], money.show(row["cents"]), row["state"], row["what"]) for row in found]
    print(layout.table(("no", "date", "who", "amount", "state", "for"), rows, right=(0, 3)))
    print("total: %s" % money.show(sum(row["cents"] for row in found)))


def register(sub):
    parser = sub.add_parser("claim", help="expense claims").add_subparsers(dest="action", required=True)
    ask = parser.add_parser("ask")
    ask.add_argument("who", type=int)
    ask.add_argument("amount")
    ask.add_argument("what")
    ask.add_argument("--date", required=True)
    ask.set_defaults(run=claim_ask)
    approve = parser.add_parser("approve")
    approve.add_argument("claim", type=int)
    approve.add_argument("--by", type=int, required=True)
    approve.set_defaults(run=claim_approve)
    refuse = parser.add_parser("refuse")
    refuse.add_argument("claim", type=int)
    refuse.set_defaults(run=claim_refuse)
    pay = parser.add_parser("pay")
    pay.add_argument("claim", type=int)
    pay.add_argument("--date", required=True)
    pay.set_defaults(run=claim_pay)
    listing = parser.add_parser("list")
    listing.add_argument("--state", choices=claims.STATES)
    listing.set_defaults(run=claim_list)
