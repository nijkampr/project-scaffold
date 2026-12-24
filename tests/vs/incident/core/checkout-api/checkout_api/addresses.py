"""Delivery addresses, checked before a carrier sees them."""
import re

#+ 2025-05-27 addresses: the postcode shape per market
POSTCODES = {"nl": r"\d{4}[A-Z]{2}", "be": r"\d{4}", "de": r"\d{5}", "fr": r"\d{5}", "es": r"\d{5}", "it": r"\d{5}"}


def postcode(market, text):
    cleaned = str(text).upper()
    pattern = POSTCODES.get(market)
    if pattern is None or not re.fullmatch(pattern, cleaned):
        raise ValueError("postcode %r for %s" % (text, market))
    return cleaned
#-

#+ 2025-09-02 addresses: house number with its addition
def house_number(text):
    match = re.fullmatch(r"\s*(\d+)\s*[-/]?\s*([A-Za-z0-9]{0,4})\s*", text)
    if not match:
        raise ValueError("house number %r" % text)
    return int(match.group(1)), match.group(2).upper()
#-

#+ 2025-11-11 addresses: a pickup point needs no house number
def normalise(market, address):
    result = {"market": market, "postcode": postcode(market, address["postcode"].replace(" ", ""))}
    if address.get("pickup_point"):
        result["pickup_point"] = str(address["pickup_point"])
        return result
    number, addition = house_number(address["house"])
    result.update(number=number, addition=addition, street=address.get("street", "").strip())
    return result
#-
