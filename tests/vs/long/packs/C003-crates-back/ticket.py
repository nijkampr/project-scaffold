KIND = "case"
SIZE = "heavy"
TITLE = "Crate complaints"
TEXT = """
HB-2430 keeps growing, everybody has something to say about the crates. Can you get it sorted before the weekend?
"""
SIBLING = "same fault"
CHANGELOG = {
    "settlement-worker": "crate refunds: what was paid goes back, whichever hall took the crate; pallets the same; one fee for a collection that was moved",
    "checkout-api": "crate collections: a stop goes to the booking of the door, whatever order the driver took",
    "ledger-service": "crate books: a refund goes to the shop that charged the order",
}
