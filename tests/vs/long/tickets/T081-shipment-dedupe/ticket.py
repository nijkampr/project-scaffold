KIND = "build"
TITLE = "Carriers send shipment events twice"
TEXT = """
Carriers send the same `shipment.updated` event again when our answer is slow, and every copy is handled as news.

In checkout, `events.intake.handle` should ignore a `shipment.updated` whose `event_id` it has handled before and
return "duplicate". The ids seen are kept in the order store, in a table `seen_shipments(event_id)`, so that a restart
does not forget them. All other events are handled as they are today.
"""
CHANGELOG = {"checkout-api": "intake: a shipment event seen before is ignored"}
