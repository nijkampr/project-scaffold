from parcel import money, quote


def build(order):
    lines = []
    for position, parcel in enumerate(order, 1):
        cents = quote.price_cents(parcel["weight_g"], parcel["zone"], parcel.get("express", False))
        lines.append({"desc": "Parcel %d" % position, "cents": cents})
        discount = quote.discount_cents(cents, position)
        if discount:
            lines.append({"desc": "Discount parcel %d" % position, "cents": -discount})
    total = 0
    for line in lines:
        total += line["cents"]
    return {"lines": lines, "total_cents": total}


def render(inv):
    out = ["%s  %s" % (line["desc"], money.fmt(line["cents"])) for line in inv["lines"]]
    out.append("Total  %s" % money.fmt(inv["total_cents"]))
    return "\n".join(out)
