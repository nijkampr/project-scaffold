KIND = "fault"
TITLE = "Belgian addresses with a box number are refused"
TEXT = """
Support says shoppers in Belgian apartment blocks cannot get through checkout, and they write their address the way
it stands on their door. Find where they are turned away in prod and fix it.

A box number is written `12 bus 3`, `12/bus 3` or `12 box 3`: the house number, the word, a space and the box number
(one or more digits). `addresses.house_number` must give `(12, "BUS3")` for each of the three, with BUS in all of
them. Whatever is accepted today stays accepted and reads as it does now. A box without a house number (`bus 3`) and
a box with more behind it (`12 bus 3 left`) stay refused.
"""
CHANGELOG = {"checkout-api": "addresses: a box number as written in Belgium is accepted"}
