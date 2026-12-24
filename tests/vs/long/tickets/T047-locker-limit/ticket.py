KIND = "records"
TITLE = "Pakjesmaat says we offer lockers for too many parcels"
FIELDS = ("contract_limit", "de_pilot_limit", "pilot_ends")
TEXT = """
Pakjesmaat complains that we offer their lockers for orders they cannot take. Before anything changes: which limits
does the carrier actually hold us to today? No change now.

Put in answers/{id}.txt, one `name: value` line each:

contract_limit: the most articles per parcel under the contract
de_pilot_limit: the most articles in the German pilot
pilot_ends: the date the pilot runs until, as YYYY-MM-DD
"""
UNCHANGED = True
WORLD = {"tickets": [{
    "id": "HB-2322", "type": "question", "status": "open",
    "created": "2026-04-09 13:40", "updated": "2026-04-09 15:55",
    "title": "Pakjesmaat: which article limits apply",
    "body": "The account desk of Pakjesmaat was asked which limits they check our lockers parcels against.",
    "comments": [["Femke Oosterhuis", "2026-04-09 15:55",
                  "Their written answer: the contract limit is 6 articles per parcel. For the pilot in Germany it is "
                  "8 articles, until 2026-07-01. After that date the contract limit applies there too."]],
    "links": []}]}
ANSWER = {"fields": FIELDS, "expect": lambda facts: {"contract_limit": "6", "de_pilot_limit": "8",
                                                     "pilot_ends": "2026-07-01"}}
