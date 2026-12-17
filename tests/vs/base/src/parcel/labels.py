from parcel import money, quote


def label_text(parcel):
    express = parcel.get("express", False)
    price = quote.price_cents(parcel["weight_g"], parcel["zone"], express)
    kg = "%d.%d" % divmod(round_tenth_kg(parcel["weight_g"]), 10)
    mode = "EXPRESS" if express else "STANDARD"
    return "ZONE %d | %s kg | %s | %s" % (parcel["zone"], kg, mode, money.fmt(price))


def round_tenth_kg(weight_g):
    return money.round_half_up(weight_g, 100)
