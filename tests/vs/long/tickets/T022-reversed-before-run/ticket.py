KIND = "fault"
TITLE = "Refunded transfer orders still get paid out"
DEPENDS = ("T016",)
TEXT = """
Finance found bank transfer orders that were refunded to the shopper and paid out to the seller all the same. In prod
a reversal that arrives while the job still waits for the morning run is answered with `reversal without a settlement`
and dropped, and the run settles the job afterwards. Check that this is what happens.

Make the reversal stick: `refund.reverse` on such a job returns True and its status becomes reversed, and the run of
`deferred.run(conn, since)` settles pending jobs only. A settled job is reversed as before, and a job we do not know is still
refused.
"""
CHANGELOG = {"settlement-worker": "refund, deferred: a reversal of a waiting job holds, and the run leaves it alone"}
