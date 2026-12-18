from parcel import invoice, money


def monthly_csv(orders):
    rows = ["order,date,parcels,total"]
    parcels = 0
    total = 0
    for order in orders:
        cents = invoice.build(order["parcels"], order.get("credits"))["total_cents"]
        parcels += len(order["parcels"])
        total += cents
        rows.append("%s,%s,%d,%s" % (order["id"], order["date"], len(order["parcels"]), money.fmt(cents)))
    rows.append("TOTAL,,%d,%s" % (parcels, money.fmt(total)))
    return "\n".join(rows) + "\n"
