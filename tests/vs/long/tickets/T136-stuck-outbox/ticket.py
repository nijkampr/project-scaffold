KIND = "fault"
TITLE = "Outbox has events stuck since yesterday"
TEXT = """
Shops say orders stopped moving on yesterday: what checkout has to tell the others is piling up in its outbox. The
queue was restarted on Thursday morning and somebody blames that, but the queue is up. Find out what holds the events
back and fix it, so that one event that cannot be sent never holds up the rest for good.

How `outbox.flush` has to behave: a send has failed when the transport raises `OSError`. A row that has failed fewer
than 10 times holds back the rows behind it, because what the others get must stay in order. When a row fails for the
10th time it is set aside: it stays in the table with `sent` = 2, the service writes
`outbox set aside id=<id> job=<job>` with the job of the event, and the same run carries on with the rows behind it.
"""
CHANGELOG = {"checkout-api": "outbox: an event that failed 10 times is set aside and the ones behind it are sent"}
WORLD = {"tickets": [{
    "id": "HB-2341", "type": "task", "status": "done", "created": "2026-06-16 14:00", "updated": "2026-06-18 07:05",
    "title": "Restart of the queue on Thursday morning",
    "body": "The queue gets its patch on Thursday at 06:30. Senders keep what they cannot deliver and try again.",
    "comments": [["Tomas Brandsma", "2026-06-18 07:05", "Restarted at 06:30, back within a minute. All consumers are "
                  "connected again."]],
    "links": []}]}
