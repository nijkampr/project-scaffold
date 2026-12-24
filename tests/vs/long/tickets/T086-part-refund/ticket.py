KIND = "build"
TITLE = "Partial refunds, split over the basket lines"
DEPENDS = ("T030",)
TEXT = """
A shopper who returns one article of five gets a part of the money back, and support does the sum by hand.

Add `refund.partial(conn, job, amount_minor, line_weights)` to the worker. It refunds `amount_minor` of a settled job,
split over the basket lines by weight, and returns the share of each line, in the order of `line_weights`. The share of
a line is off from its exact part by weight by less than a cent. The job stays `settled`, the rest of it still is. More
than the amount of the job raises ValueError and changes nothing.
"""
CHANGELOG = {"settlement-worker": "refund: a part of a job can be refunded, split over the basket lines"}
