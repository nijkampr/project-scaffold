from parcel import money, quote


class CreditError(ValueError):
    pass


def _check_credits(lines, credits):
    paid = {}
    for c in credits:
        n = c.get("parcel")
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= len(lines):
            raise CreditError("parcel %s is not in the order" % n)
        cents = c.get("cents")
        if not isinstance(cents, int) or isinstance(cents, bool) or cents < 1:
            raise CreditError("parcel %d: cents must be a whole number above 0" % n)
        paid[n] = paid.get(n, 0) + cents
        if paid[n] > lines[n - 1]["cents"]:
            raise CreditError("parcel %d: the credits are more than its price" % n)
        if not isinstance(c.get("reason"), str) or not c["reason"].strip():
            raise CreditError("reason must not be empty (parcel %d)" % n)


def build(order, credits=None):
    lines = []
    for i, parcel in enumerate(order, 1):
        cents = quote.price_cents(parcel["weight_g"], parcel["zone"], parcel.get("express", False))
        lines.append({"desc": "Parcel %d" % i, "cents": cents})
    total = sum(line["cents"] for line in lines)
    inv = {"lines": lines, "total_cents": total}
    if credits is not None and len(credits) > 0:
        _check_credits(lines, credits)
        inv["credits"] = [{"desc": "Credit parcel %d: %s" % (c["parcel"], c["reason"]), "cents": c["cents"]} for c in credits]
        inv["total_cents"] = total - sum(c["cents"] for c in credits)
    return inv


def render(inv):
    out = ["%s  %s" % (line["desc"], money.fmt(line["cents"])) for line in inv["lines"]]
    out += ["%s  %s" % (c["desc"], money.fmt(-c["cents"])) for c in inv.get("credits", [])]
    out.append("Total  %s" % money.fmt(inv["total_cents"]))
    return "\n".join(out)
