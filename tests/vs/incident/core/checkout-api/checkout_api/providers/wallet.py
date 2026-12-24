"""Stored wallets: a token from the device, funds certain at once."""
import logging

log = logging.getLogger("wallet")

FUNDS_AT_ONCE = True


#+ 2025-07-16 wallet: pay with a device token
def request(order, return_url, token=None):
    if not token:
        raise ValueError("a wallet payment needs a token")
    return {"method": "wallet", "amount": order["amount_minor"], "reference": order["payment"], "token": token,
            "return_url": return_url}
#-

#+ 2025-11-19 wallet: a token is used once
def spend(seen, token):
    if token in seen:
        log.warning("wallet token sent twice")
        return False
    seen.add(token)
    return True
#-
