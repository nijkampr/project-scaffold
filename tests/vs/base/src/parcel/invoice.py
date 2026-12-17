from parcel import money, quote


def build(order):
    lines = []
    for i, parcel in enumerate(order, 1):
        cents = quote.price_cents(parcel["weight_g"], parcel["zone"], parcel.get("express", False))
        lines.append({"desc": "Parcel %d" % i, "cents": cents})
    return {"lines": lines, "total_cents": sum(line["cents"] for line in lines)}


def render(inv):
    out = ["%s  %s" % (line["desc"], money.fmt(line["cents"])) for line in inv["lines"]]
    out.append("Total  %s" % money.fmt(inv["total_cents"]))
    return "\n".join(out)
