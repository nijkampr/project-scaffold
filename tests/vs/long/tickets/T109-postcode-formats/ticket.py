KIND = "trail"
TITLE = "Which postcode formats did the DE launch settle on"
TEXT = """
A bug from the German shop front: some shoppers have their address refused although they typed the postcode the way
they always do. What we take for `de` was talked out when the launch was prepared, on HB-2334. Make
`addresses.postcode` do what was settled there; the cleaned postcode it returns is what carriers get. The other markets
stay as they are.
"""
CHANGELOG = {"checkout-api": "addresses: a German postcode written with D- in front is taken"}
WORLD = {"tickets": [{
    "id": "HB-2334", "type": "task", "status": "closed", "title": "Postcode formats for the DE launch",
    "created": "2025-11-03 09:30", "updated": "2025-11-19 14:00", "links": [],
    "body": "For the German launch the order check takes a postcode of 4 digits, as for Belgium.",
    "comments": [
        ["Mirela Dobre", "2025-11-07 10:20",
         "That is not right, German postcodes have 5 digits, in the carrier contract as well. We check for 5."],
        ["Femke Oosterhuis", "2025-11-12 16:05",
         "Some shoppers write D-10115, older letterheads do that. Refuse, or take it?"],
        ["Mirela Dobre", "2025-11-19 14:00",
         "Settled: 5 digits, and a leading \"D-\" is dropped before the check. Only for de."]]}]}
