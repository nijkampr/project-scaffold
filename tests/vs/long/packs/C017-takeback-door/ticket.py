KIND = "case"
TITLE = "Goods given to the driver"
TEXT = """
HB-2570, the complaints about goods that go home with the driver keep piling up. Can you fix it?
"""
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "goods given to a driver: a press that is sent twice is taken once",
    "settlement-worker": "goods given to a driver: a single piece of a pack gets its share; no claim on a carrier for what was not shown at the door",
    "ledger-service": "goods given to a driver: late word still puts broken goods in the bin; VAT at the rate of the thing; a scan sent twice counts once",
}
