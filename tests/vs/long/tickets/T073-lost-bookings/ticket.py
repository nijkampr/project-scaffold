KIND = "fault"
DEPENDS = ("T071",)  # both change the publishing line of book.py
TITLE = "Some bookings never show up in the worker (HB-2268)"
TEXT = """
HB-2268: a few bookings are in the books and the worker never hears of them. Find out why and make sure an event cannot
get lost that way again when the queue is away for longer than the attempts take.

After `book.book_and_publish` could not publish, the booking is written as before, nothing is raised, and the event
waits in the outbox of the ledger, where `outbox.flush(conn, send)` delivers it later. An event that went out at once
does not go there.
"""
CHANGELOG = {"ledger-service": "book: an event the queue did not take waits in the outbox"}
WORLD = {"comments": {"HB-2268": [("Femke Oosterhuis", "2026-05-07 10:40",
                                   "Three sellers this week: the booking is there and the order is not paid. For example "
                                   "J-7c3a91e4 from Tuesday and J-4e9d2a67 from yesterday.")]}}
