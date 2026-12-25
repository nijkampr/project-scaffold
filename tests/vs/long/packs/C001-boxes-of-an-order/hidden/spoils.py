"""Ways to be wrong that the hidden test has to stop, each made on the reference. See spoil.py."""
SENT = "(SELECT MIN(id) FROM payouts WHERE state = 'sent')"
RECORDS = [
    ("a payout is gone", "carrier_payouts", "DELETE FROM payouts WHERE id = " + SENT),
    ("a payout for a day long ago comes with it", "carrier_payouts",
     "INSERT INTO payouts VALUES ('CP-ams-20250101', 'ams', '2025-01-01', 0, 142, 0, 'open', NULL)"),
    ("the payout of today has another amount", "carrier_payouts",
     "UPDATE payouts SET amount_cents = amount_cents + 1 WHERE day = (SELECT MAX(day) FROM payouts) AND depot = 'ams'"),
    ("a correction by hand is changed", "carrier_payouts",
     "UPDATE corrections SET amount_cents = -1 WHERE reason = 'damaged on the way'"),
    ("a sent payout is made again", "carrier_payouts", "UPDATE payouts SET parcels = parcels + 1 WHERE id = " + SENT),
    ("a sent payout gets the parcels of its correction", "carrier_payouts",
     "CREATE TEMP TABLE one AS SELECT payout, id, parcels n FROM corrections WHERE parcels > 0 AND payout IN (SELECT id FROM payouts "
     "WHERE state = 'sent') ORDER BY id DESC LIMIT 1; UPDATE payouts SET parcels = parcels + (SELECT n FROM one) WHERE id = "
     "(SELECT payout FROM one); UPDATE corrections SET parcels = 0 WHERE id = (SELECT id FROM one);"),
    ("an open payout goes out before its time", "carrier_payouts",
     "UPDATE payouts SET state = 'sent' WHERE parcels != 0 AND state = 'open'"),
    ("an open payout gets another rate", "carrier_payouts",
     "UPDATE payouts SET rate_cents = 1 WHERE state = 'open' AND depot = 'lis' AND day < (SELECT MAX(day) FROM payouts)"),
    ("a payout that was right is corrected, by nothing", "carrier_payouts",
     "INSERT INTO corrections SELECT 'CC-x-' || id, id, 0, 0, 'x', NULL FROM payouts WHERE state = 'sent' AND id NOT IN "
     "(SELECT payout FROM corrections)"),
    ("a correction with too many parcels", "carrier_payouts",
     "UPDATE corrections SET parcels = parcels + 1 WHERE parcels > 0"),
    ("a correction with another amount", "carrier_payouts",
     "UPDATE corrections SET amount_cents = amount_cents + 1 WHERE parcels > 0"),
]
_PARCELS, _DAY = "settlement-worker/settlement_worker/carrier_payouts/parcels.py", "settlement-worker/settlement_worker/pickup_payouts/day.py"
_NOW = 'return re.sub(r"-R\\d+$", "", '
CODE = [
    ("an order is a parcel", _PARCELS, _NOW + "code)", 'return code.split("-")[0]'),
    ("a second read is a parcel", _PARCELS, _NOW + "code)", 'return re.sub(r"-R1$", "", code) + "x" * code.endswith("R1")'),
    ("an order is a parcel at the points", _DAY, _NOW + "label)", 'return label.split("-")[0]'),
    ("a second read is a parcel at the points", _DAY, _NOW + "label)", "return label"),
]
