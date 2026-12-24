"""Belgian shoppers with a box number are refused: the gateway sees a 422, checkout says which field it was."""
import datetime as dt

import logs
from rng import Stream

FIRST, LAST = dt.date(2026, 3, 28), dt.date(2026, 4, 10)
_HEAD = '''import re

'''
_NORMALISE = '''def normalise(market, address):
    result = {"market": market, "postcode": postcode(market, address["postcode"].replace(" ", ""))}
'''
_HOUSE = '''    number, addition = house_number(address["house"])
'''
COMMITS = [("checkout-api", "2026-02-24T11:45", "Mirela Dobre", "addresses: say which field of an address was refused",
            [("checkout_api/addresses.py", _HEAD, '''import logging
import re

log = logging.getLogger("addresses")

'''),
             ("checkout_api/addresses.py", _NORMALISE, '''def normalise(market, address):
    try:
        cleaned = postcode(market, address["postcode"].replace(" ", ""))
    except ValueError:
        log.info("address refused market=%s field=postcode", market)
        raise
    result = {"market": market, "postcode": cleaned}
'''),
             ("checkout_api/addresses.py", _HOUSE, '''    try:
        number, addition = house_number(address["house"])
    except ValueError:
        log.info("address refused market=%s field=house", market)
        raise
''')])]


def lines(context, env, day):
    if env != "prod" or not FIRST <= day <= LAST:
        return []
    stream = Stream(context.seed, "long", "boxes", day.isoformat())
    hosts, found = logs.HOSTS[env], []
    refused = [("be", "house")] * stream.between(14, 22) + [("nl", "house")] * stream.between(0, 1) \
        + [(stream.pick(("nl", "de")), "postcode")] * stream.between(1, 3)
    for market, field in refused:
        at = logs.day_start(day) + stream.between(6 * 3600000, 23 * 3600000)
        took, size = stream.between(6, 40), stream.between(340, 900)
        gateway, host = stream.pick(hosts[logs.GW]), stream.pick(hosts[logs.CO])
        found.append((at, logs.CO, host, "INFO", "addresses", "address refused market=%s field=%s" % (market, field)))
        found.append((at + 2, logs.CO, host, "INFO", "api", "POST /v1/orders 422 %dms" % took))
        found.append((at + 4, logs.GW, gateway, "INFO", "access", "POST /v1/orders 422 bytes=%d ms=%d req=r-%s"
                      % (size, took + 2, stream.hex(8))))
    return found
