from parcel import money, quote, rates


def build(order):
    lines = []
    for i, parcel in enumerate(order, 1):
        express = parcel.get("express", False)
        cents = quote.price_cents(parcel["weight_g"], parcel["zone"], express)
        lines.append({"desc": "Parcel %d" % i, "cents": cents})
        if i >= 3:
            base = rates.base_cents(parcel["weight_g"], parcel["zone"])
            off = money.round_half_up(base * 15, 100)
            off = min(off, max(cents - rates.MIN_CHARGE_CENTS, 0))
            if off > 0:
                lines.append({"desc": "Discount parcel %d" % i, "cents": -off})
    return {"lines": lines, "total_cents": sum(line["cents"] for line in lines)}


def render(inv):
    out = ["%s  %s" % (line["desc"], money.fmt(line["cents"])) for line in inv["lines"]]
    out.append("Total  %s" % money.fmt(inv["total_cents"]))
    return "\n".join(out)
