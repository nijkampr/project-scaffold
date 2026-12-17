from parcel import money, quote, rates


def _price(parcel):
    base = rates.base_cents(parcel["weight_g"], parcel["zone"])
    if parcel.get("express"):
        base += money.round_half_up(base * rates.EXPRESS_PERCENT, 100)
    return max(base, rates.MIN_CHARGE_CENTS) + (quote.REMOTE_SURCHARGE_CENTS if parcel["zone"] == 4 else 0)


def monthly_csv(orders):
    rows = ["order,date,parcels,total"]
    parcels = 0
    total = 0
    for order in orders:
        cents = sum(_price(p) for p in order["parcels"])
        parcels += len(order["parcels"])
        total += cents
        rows.append("%s,%s,%d,%s" % (order["id"], order["date"], len(order["parcels"]), money.fmt(cents)))
    rows.append("TOTAL,,%d,%s" % (parcels, money.fmt(total)))
    return "\n".join(rows) + "\n"
