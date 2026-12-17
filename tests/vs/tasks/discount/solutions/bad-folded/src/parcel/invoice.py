from parcel import money, quote, rates


def build(order):
    lines = []
    for i, parcel in enumerate(order, 1):
        express = parcel.get("express", False)
        cents = quote.price_cents(parcel["weight_g"], parcel["zone"], express)
        if i >= 3:
            off = money.round_half_up(cents * 15, 100)
            cents = max(cents - off, rates.MIN_CHARGE_CENTS)
        lines.append({"desc": "Parcel %d" % i, "cents": cents})
    return {"lines": lines, "total_cents": sum(line["cents"] for line in lines)}


def render(inv):
    out = ["%s  %s" % (line["desc"], money.fmt(line["cents"])) for line in inv["lines"]]
    out.append("Total  %s" % money.fmt(inv["total_cents"]))
    return "\n".join(out)
