KIND = "case"
TITLE = "Price match complaints"
TEXT = """
HB-2640 is getting long and the shops have joined the customers in it. Can you sort it out before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "match lists: a line of another pack size is no offer; match drops: a hand-over counts on the day of its round",
    "settlement-worker": "match paybacks: the newest list of a rival counts, and each thing on the day it was handed over; "
                         "price proposals the same",
    "ledger-service": "match books: every payback is booked, also the second one of an order",
}
