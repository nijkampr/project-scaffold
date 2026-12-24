"""The keys each type of event must carry: what all of them have, and what its type adds."""

COMMON = ("event_id",)

PER_TYPE = {
    "payment.authorized": ("job", "amount_minor", "currency", "merchant"),
    "entry.booked": ("job", "entry_id", "txn_ref", "amount_minor"),
    "entry.reversed": ("job", "entry_id", "reason"),
    "partner.notice": ("topic",),
}
