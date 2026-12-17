# Remote-area surcharge

Status: not built yet. The owner's rule:

1. A parcel to zone 4 pays a remote-area surcharge of 300 cents on top of its price. Parcels to zones 1 to 3 pay nothing extra.
2. The surcharge is a flat amount. The express percentage is worked out on the shipping price alone, the surcharge is not part of it.
3. Every place that shows or adds up a price uses `quote.price_cents` (see `api.md`), so the surcharge has to show in the label, the invoice, the monthly report and the command line.
4. The label of a zone 4 parcel has the word REMOTE after the zone: `ZONE 4 REMOTE | 1.5 kg | STANDARD | 15.50`. All other labels keep their format.
