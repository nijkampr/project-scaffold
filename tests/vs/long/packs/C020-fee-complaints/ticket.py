KIND = "case"
TITLE = "The list in HB-2600"
TEXT = "HB-2600 is getting longer every day. Can you sort it out?"
SIBLING = "same fault"
CHANGELOG = {
    "checkout-api": "a delivery is priced on the basket at closing, and a promised free one is kept for a delivery that costs "
                    "something",
    "settlement-worker": "an order is charged once, and nothing is taken for one the driver waived at the door",
    "ledger-service": "books and hall figures take each charge and credit once, not each order once",
}
